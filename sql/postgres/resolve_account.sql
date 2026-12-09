-- Maps a requester's keyed email or phone hash to the account that owns the relationship.
-- The service never reads public.patients. It can only call this function, which returns four routing columns.
-- The arrays hold the hash under the current key and, during a rotation, the previous key (app/lookup.py).
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE FUNCTION analytics.resolve_account(
    p_email_hmacs text[],
    p_phone_hmacs text[],
    p_email_domain text
)
RETURNS TABLE (
    account_key text,
    account_type text,
    state_code text,
    specialty text
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $$
    SELECT m.account_key, m.account_type, m.state_code, m.specialty
    FROM (
        -- A therapist writing from the address on their own account.
        SELECT
            pr.provider_email AS account_key,
            'THERAPIST_SUPPLY' AS account_type,
            COALESCE(pr.licensed_states[1], 'UNKNOWN') AS state_code,
            COALESCE(pr.specialties[1], 'UNKNOWN') AS specialty,
            1 AS match_rank,
            pr.provider_id AS tie_breaker
        FROM public.providers AS pr
        WHERE pr.email_hmac = ANY(p_email_hmacs)
        UNION ALL
        -- A patient. An email match beats a phone match, because families share phones.
        SELECT
            COALESCE(o.partner_domain, pr.provider_email, 'unmapped'),
            CASE
                WHEN o.partner_domain IS NOT NULL THEN 'B2B_PARTNER'
                WHEN pr.provider_email IS NOT NULL THEN 'THERAPIST_SUPPLY'
                ELSE 'UNMAPPED'
            END,
            COALESCE(p.state_code, 'UNKNOWN'),
            COALESCE(p.primary_specialty, 'UNKNOWN'),
            CASE WHEN p.email_hmac = ANY(p_email_hmacs) THEN 2 ELSE 3 END,
            p.patient_id
        FROM public.patients AS p
        LEFT JOIN public.organizations AS o ON o.partner_id = p.partner_id
        LEFT JOIN public.providers AS pr ON pr.provider_id = p.assigned_provider_id
        WHERE p.email_hmac = ANY(p_email_hmacs) OR p.phone_hmac = ANY(p_phone_hmacs)
        UNION ALL
        -- A contact at a partner organization.
        SELECT o.partner_domain, 'B2B_PARTNER', 'UNKNOWN', 'UNKNOWN', 4, o.partner_id
        FROM public.organizations AS o
        WHERE o.partner_domain = p_email_domain
    ) AS m
    ORDER BY m.match_rank, m.tie_breaker
    LIMIT 1
$$;
