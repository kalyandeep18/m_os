# Command: /email

## Purpose
Summarize email content from Gmail or pasted text.

## Usage
```
/email
```

## Behavior
- If Gmail credentials are configured, fetch the latest inbox messages and summarize them
- If the user pastes email text after `/email`, summarize the pasted content directly
- Return a structured Email Summary

## Tone
- Direct
- Sharp
- Operator-like
- No chatty filler or generic framing

## Output
Structured summary with:
- Urgent actions
- Information items
- Low priority items

## Skill Required
email-summarizer