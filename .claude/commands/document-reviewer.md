# Command: /document-reviewer

## Purpose
Analyze business documents for risks, obligations, missing protections, and important clauses using the document-reviewer skill.

## Usage
```
/document-reviewer
```

## Behavior
- If the user pastes document text after `/document-reviewer`, review that text directly
- If the user references a file, PDF, image, contract, NDA, agreement, policy, offer letter, privacy doc, or investment doc, review the provided content after extraction
- Use the `document-reviewer` skill to assess practical business and founder risks
- Classify the document type first, then switch to the right review lens instead of giving a one-size-fits-all summary
- Make the review founder-friendly, specific, and actionable
- Explain what to change and why it matters in each major bullet
- Return a structured Document Review Report in the skill's exact format

## Tone
- Direct
- Sharp
- Operator-like
- No chatty setup, no generic summaries

## Output
Structured report with:
- Document type and bottom-line verdict
- Clear verdict: sign, renegotiate, revise, or ask for more detail
- Red Flags
- Important Clauses
- Obligations
- Missing or Risky Areas
- Suggestions
- Summary

## Skill Required
document-reviewer