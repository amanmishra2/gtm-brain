-- Minimal stand-in for the care database, holding only the columns the analytics views read. Synthetic rows only.
CREATE TABLE public.organizations (
    partner_id text PRIMARY KEY,
    partner_domain text,
    partner_name text,
    onboarding_status text
);

CREATE TABLE public.providers (
    provider_id text PRIMARY KEY,
    provider_email text,
    email_hmac text,
    license_type text,
    licensed_states text[],
    specialties text[],
    onboarding_status text,
    go_live_date date,
    weekly_open_slots integer
);

CREATE TABLE public.patients (
    patient_id text PRIMARY KEY,
    partner_id text,
    assigned_provider_id text,
    email_hmac text,
    phone_hmac text,
    state_code text,
    primary_specialty text,
    last_active_at timestamptz,
    onboarding_completed boolean
);

CREATE TABLE public.sessions (
    session_id bigint GENERATED ALWAYS AS IDENTITY,
    provider_id text,
    patient_id text,
    status text,
    scheduled_at timestamptz
);

CREATE TABLE public.rematches (
    rematch_id bigint GENERATED ALWAYS AS IDENTITY,
    previous_provider_id text,
    created_at timestamptz
);

CREATE TABLE public.app_events (
    event_id bigint GENERATED ALWAYS AS IDENTITY,
    provider_id text,
    partner_id text,
    severity text,
    created_at timestamptz
);

CREATE TABLE public.patient_intakes (
    intake_id bigint GENERATED ALWAYS AS IDENTITY,
    patient_id text,
    state_code text,
    primary_specialty text,
    payment_type text,
    first_session_booked boolean,
    hours_to_first_session numeric,
    matched_provider_id text,
    created_at timestamptz
);
