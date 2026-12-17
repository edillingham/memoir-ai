# Cross-conversation recall experiment

## Status

Experimental implementation complete.
Production recall disabled due to insufficient attribution accuracy.

## Objective

Provide the memoir interviewer with historical conversational
context while preserving offline operation, responsiveness,
and factual accuracy.

## Validated

- Gemma 3 12B supports the tested historical corpus at 48K context.
- Initial context processing is slower than subsequent cached requests.
- Interactive recall is acceptably responsive after initial processing.
- Native Open WebUI Filter integration works.
- Existing conversations can be retrieved without additional services.
- Provisioning succeeds on repeated execution.
- Historical context can be narrowed using a private search term.

## Failed acceptance criteria

Recall accuracy is insufficient for production use.

Observed failures:

- Incorrect attribution of pronouns to individuals.
- Conflation of distinct individuals.
- Unsupported assumptions that different names are aliases.
- Generation of incorrect historical details.

These failures occurred in both standalone and integrated tests.
Reducing the historical context did not establish reliable attribution.

## Implementation

- config/interviewer-recall.py
- config/interviewer-params.json
- scripts/configure-webui.py
- scripts/test-archive-recall.py
- scripts/test-archive-recall.sh

The Filter is installed but disabled by provisioning.
Fresh-install provisioning has not been independently tested.

## Future investigation

- Evidence-grounded, on-demand recall using the existing researcher.
- Explicit person and relationship annotations.
- Recognition and clarification of ambiguous references.
- Separation of user-confirmed facts from model-generated inferences.
- Evaluation of more capable models against attribution-specific tests.

Do not enable production recall until attribution accuracy is
demonstrably acceptable.
