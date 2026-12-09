# Pre-merge checklist

For any pull request that touches `context/`, `playbooks/`, `market_memory/` or `prompts/`. Claude repeats what these files say, so a mistake here reaches customers' inboxes.

## Checked by CI

`python -m app.validator` fails the build if one of these is not true.

1. No `[PLACEHOLDER]` or blank date is left. An undecided fact is written `[TBD — DO NOT GUESS]`.
2. Every context and playbook file has an owner, a review cadence and a real `last_updated` date.
3. No Social Security number, patient ID, API key, real phone number or real email address appears in any Markdown file.
4. Links between files work, and every file named in the docs exists.
5. Each prompt's context files exist and its JSON keys match its schema.
6. The red lines and ticket tags in the docs match the ones in the code.

## Checked by a reviewer from another team

- [ ] Numbers instead of adjectives. "Within 48 hours", not "fast".
- [ ] Therapist copy and patient copy are separate.
- [ ] Each red line is written so a person could test a sentence against it.
- [ ] No story about a real patient, even without a name.
- [ ] Every outside link loads and still says what we claim it says.
