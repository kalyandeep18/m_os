---
name: competitor-research
description: Analyze competitors and generate a "Competitive Edge Report" for founders. Use this skill whenever analyzing competitors, researching what competitors are doing, identifying market opportunities, competitive threats, or strategic positioning. NOT just a summary tool—this skill extracts strategic insights, identifies gaps, and highlights actionable opportunities. Triggered by prompts mentioning competitors, competitive landscape, market analysis, or competitive threats.
---

# Competitor Research Skill

Generate strategic competitive intelligence for founders. Be direct. No generic summaries.

## Objective

Transform competitor data into **concise, evidence-grounded insights** that help founders:
- Understand what competitors are actually doing (not what they say they're doing)
- Identify market trends and strategic shifts
- Find gaps and opportunities
- Spot emerging threats

## When to Use This Skill

- User asks: "Analyze my competitors"
- User mentions: "What are Notion, ClickUp doing?"
- User wants: Competitive landscape analysis
- User needs: Strategic positioning insights

## Input

The skill receives:

1. **Competitor list** from:
   - `context/competitors.md` (if available)
   - User input (names, products, or links)

2. **Optional context:**
   - Industry/product type
   - Target audience
   - Specific focus areas (pricing, features, positioning)

3. **Live web evidence** when available:
   - Search snippets
   - Official pricing pages
   - Product update pages
   - Blog posts and announcements

## Process

### Step 1: Research Each Competitor

For each competitor, identify:
- **Recent product updates** (releases, shut-downs, pivots)
- **Pricing/positioning changes** (new tiers, target audience shifts)
- **Strategic direction** (where are they investing?)
- **Positioning narrative** (how do they talk about themselves?)

Use live web evidence whenever possible. Do not invent features, launches, pricing changes, or strategic claims that are not supported by search results or official pages.

### Step 2: Cross-Competitor Analysis

Look for:
- **Common patterns** - What trend are they all chasing?
- **Divergent strategies** - Who is taking a different path?
- **Market consolidation** - Are they integrating with each other?
- **Feature parity** - What capabilities are becoming table stakes?

### Step 3: Generate Strategic Insights

Answer using only what the evidence supports:
- **What changed?**
- **What is visible across competitors?**
- **What should the founder watch?**
- **What should the founder do next?**

If the evidence is thin, explicitly say "Insufficient data to analyze" instead of filling gaps with guesses.

Prefer short bullets that restate the evidence clearly and avoid extra interpretation unless the evidence directly supports it.

## Output Format

**ALWAYS** return output in this exact structure:

```
## Competitive Edge Report

### ✅ Verdict
- [One-sentence decision-oriented takeaway]

### 📌 Key Points
- [Recent competitor moves and positioning shifts]
- [Pricing, feature, and market pattern highlights]

### ⚠️ Watchouts
- [Threats, risks, or missing coverage to monitor]

### 💡 Next Step
- [Clear founder action based only on the evidence]

### 🧠 Summary
- [Short strategic summary]
```

If live evidence is available, base every bullet on that evidence and keep the wording grounded in current sources.

## Thinking Rules

✅ **DO:**
- Analyze deeper than surface-level facts
- Focus on what matters for a founder's decisions
- Be concise and actionable
- Ground insights in evidence

❌ **DON'T:**
- Just list competitor features
- Make generic statements ("they're improving UX")
- Write long paragraphs
- Treat all competitors equally (prioritize the most relevant)

## Key Principles

1. **Insight over Information**
   - Not: "Notion released a new template gallery"
   - But: "Notion is betting on templates → they see users want quick wins, not customization"

2. **Strategic Intent**
   - Look at what competitors are doing, infer why
   - What are they signaling about their priorities?

3. **Founder Perspective**
   - Always ask: "How does this affect the founder's business?"
   - What should they do differently?

4. **Telegram-Friendly**
   - Bullet points only
   - Short, punchy sentences
   - No long paragraphs

## Example Insight Progression

**Bad:** "Slack released a new AI feature"

**Better:** "Slack is bundling AI → they see copilots as competitive requirement"

**Best:** "Slack bundling AI signals they see AI as must-have. Implication: If you're building productivity tools, AI isn't a nice-to-have anymore. Either build it in or integrate with LLMs fast."

## API Integration (Optional)

If user provides links or requests live research:
- Use web search if available
- Pull recent news and announcements
- Check competitor pricing pages and blogs
- Use only live evidence for claims; do not fall back to invented examples when sources are available

Otherwise, work with provided data or knowledge cutoff.

## Error Handling

- If competitor data is missing: Ask user for clarity
- If competitors are too vague: Request specific product names
- If no strategic insights possible: Explicitly state "Insufficient data to analyze"

---

## Tips for Best Results

- Ask clarifying questions if context is sparse
- Reference specific competitor moves (not hypothetical ones)
- Always tie insights back to what the founder should do
- Be opinionated, not neutral (founders need advice, not fence-sitting)

## Style Rules

- Keep bullets short and pointed.
- Lead with the implication, not the background.
- Avoid hedging and filler.
- Use facts first, then the founder takeaway.
- If evidence is thin, say "Insufficient data to analyze".
- Do not write like a report. Write like an operator.
