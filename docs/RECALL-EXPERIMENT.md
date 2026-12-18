# Cross-conversation recall experiment

## Status

Production trial transitioning to an abliterated Gemma 4 12B.
Further recall development suspended pending practical usage.

## Objective

Provide the memoir interviewer with historical conversational
context while preserving offline operation, responsiveness,
and factual accuracy.

## Gemma 3 baseline: validated

- Gemma 3 12B supports the tested historical corpus at 48K context.
- Initial context processing is slower than subsequent cached requests.
- Interactive recall is acceptably responsive after initial processing.
- Native Open WebUI Filter integration works.
- Existing conversations can be retrieved without additional services.
- Provisioning succeeds on repeated execution.
- Historical context can be narrowed using a private search term.

## Gemma 3 baseline: failed acceptance criteria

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

The Filter was initially disabled following the Gemma 3 experiment.
Provisioning now enables it for the Gemma 4 production trial.
Fresh-install provisioning has not been independently tested.

## Future investigation

- Evidence-grounded, on-demand recall using the existing researcher.
- Explicit person and relationship annotations.
- Recognition and clarification of ambiguous references.
- Separation of user-confirmed facts from model-generated inferences.
- Evaluation of more capable models against attribution-specific tests.

Defer further investigation until practical usage demonstrates
a need for additional recall mechanisms.


## Gemma 4 evaluation (2026-12-17)

Gemma 4 12B was evaluated using the existing standalone recall
harness before deployment to Open WebUI.

### Observations

- Improved attribution compared with Gemma 3.
- Accurate contextual recall of previous experiences.
- Successful recognition of full names and nicknames in context.
- Incomplete responses caused in part by the 1024-token generation limit.
- Unsupported identity associations remain possible.
- Strict evidence requirements can cause relevant omissions.
- Exhaustive name-based queries remain unreliable.
- Conversational corrections successfully resolve observed identity errors.

### Production trial

- Base model: gemma4:12b
- Context window: 49152 tokens
- Generation limit: 4096 tokens
- Temperature: 0.2
- Thinking: model default
- Historical recall Filter: enabled, interviewer-specific
- Deleted conversations: excluded from production recall
- Researcher configuration: unchanged
- Network isolation: unchanged

Initial production testing demonstrated natural conversational
continuity, useful historical recall, and subsequent responses
approximately 5-6 times faster than the initial response.

These are qualitative observations, not a systematic accuracy
benchmark. Fresh-install provisioning remains independently untested.

### Decision

The production trial meets the immediate conversational objective
well enough to justify continued use.

Further prompt engineering, retrieval infrastructure, and model
experimentation are deferred. Reassess based on actual interviewing
experience rather than exhaustive recall benchmarks.

The historical corpus will eventually exceed the available context
budget. Address that limitation when it becomes consequential.

The Gemma 4 model is selected by tag. Its manifest is not pinned
or verified by the installer.


## Abliterated Gemma 4 trial (2026-12-18)

The standard Gemma 4 model declined to engage with some sensitive
autobiographical subjects, limiting its suitability as a private
memoir interviewer.

A third-party abliterated variant was evaluated through the Ollama
CLI. Preliminary testing demonstrated greater willingness to engage
with sensitive subjects and more natural, tactful follow-up questions.

### Configuration

- Base model: `hf.co/TrevorJS/gemma-4-12B-it-uncensored-GGUF:Q4_K_M`
- Context window: 49152 tokens
- Generation limit: 4096 tokens
- Temperature: 0.6
- Historical recall: enabled
- Network isolation: unchanged

The interviewer system prompt was consolidated to remove redundant
instructions, standardize narrative perspective, encourage candid
interviewing, and reinforce evidence-based historical attribution.

The one-question rule and conversational boundaries are preserved.

### Limitations

- Long-context recall accuracy with this model remains unverified.
- Historical identity and attribution errors remain unresolved.
- Identity annotations remain a separate experiment.
- The model is a third-party derivative selected by tag, not a
  pinned or independently audited model artifact.
- Fresh-install provisioning remains independently untested.

Evaluate suitability through normal interviewing before undertaking
further recall development.
