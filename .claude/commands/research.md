# Command: /research

## Purpose
Generate a concise, evidence-grounded Competitive Edge Report by analyzing competitors using the competitor-research skill.

## Usage
```
/research
```

## Behavior
- Loads competitor list from `context/competitors.md`
- Uses the `competitor-research` skill to summarize live web evidence only
- Returns a structured Competitive Edge Report
- Reports competitive moves, pricing changes, trends, risks, and founder recommendations in short bullets

## Tone
- Direct
- Sharp
- Operator-like
- No generic commentary or soft framing

## Output Format
- 🔥 Key Moves
- 💰 Pricing & Positioning Changes
- 📈 Market Trends
- 🚀 Opportunities
- ⚠️ Threats
- 🧠 Strategic Recommendation

## Error Handling
- If competitors.md is missing: asks user to provide competitors
- If competitors list is empty: returns message to add competitors
- If live evidence is thin: returns "Insufficient data to analyze" instead of guessing

## Integration
- Triggers: competitor-research skill
- Data source: context/competitors.md
- Output: Telegram message with structured report
