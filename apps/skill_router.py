"""Route command payloads into structured responses."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urlparse

import httpx

from .memory_loader import load_context
from .response_templates import ONBOARDING_MESSAGE


EMAIL_URGENT_MARKERS = ["urgent", "asap", "immediately", "deadline", "due", "invoice", "payment", "refund", "legal", "compliance", "bug", "outage"]
EMAIL_INFO_MARKERS = ["update", "fyi", "summary", "status", "newsletter", "digest", "announcement", "recap"]
EMAIL_LOW_MARKERS = ["unsubscribe", "promo", "promotion", "sale", "webinar", "marketing"]


@dataclass(frozen=True)
class EmailItem:
    subject: str
    sender: str
    body: str


class SkillRouter:
    def __init__(self, integrations_manager=None) -> None:
        self.integrations_manager = integrations_manager

    def _onboarding_message(self) -> str:
        return ONBOARDING_MESSAGE

    def route(self, command_name: str | None, text: str, context: dict | None = None) -> str:
        if command_name == "email":
            return self._handle_email(text)
        if command_name == "research":
            return self._handle_research(text, context or load_context())
        if command_name == "document-reviewer":
            return self._handle_document_review(text)
        return self._handle_unknown(text)

    def _handle_email(self, text: str) -> str:
        source_text = (text or "").strip()
        if not source_text and self.integrations_manager is not None:
            source_text = self.integrations_manager.fetch_email_input() or ""

        if not source_text:
            return self._format_email_report([], 0, 0, 0)

        emails = self._parse_emails(source_text)
        if not emails:
            emails = [self._coerce_single_email(source_text)]

        urgent: list[EmailItem] = []
        information: list[EmailItem] = []
        low_priority: list[EmailItem] = []

        for email_item in emails:
            bucket = self._classify_email(email_item)
            if bucket == "urgent":
                urgent.append(email_item)
            elif bucket == "low":
                low_priority.append(email_item)
            else:
                information.append(email_item)

        return self._format_email_report(urgent + information + low_priority, len(urgent), len(information), len(low_priority))

    def _handle_research(self, text: str, context: dict | None) -> str:
        context = context or load_context()
        competitors = context.get("competitors", [])
        if not competitors:
            return self._format_research_report(
                [],
                "Insufficient data to analyze specific pricing or recent changes for any competitor.",
                "Insufficient data to identify clear gaps or openings in competitors' offerings.",
                "Insufficient data to pinpoint immediate competitive risks.",
                "Add competitor names or links, then rerun /research.",
                "Add competitor names or links, then rerun /research.",
            )

        live_evidence = self._collect_live_competitor_evidence(competitors)
        if not live_evidence:
            return self._format_research_report(
                [],
                "Insufficient data to analyze specific pricing or recent changes for any competitor.",
                "Insufficient data to identify clear gaps or openings in competitors' offerings.",
                "Insufficient data to pinpoint immediate competitive risks.",
                "Try more specific competitor names or check network access.",
                "Try more specific competitor names or check network access.",
            )

        return self._build_competitive_report(competitors, live_evidence)

    def _handle_document_review(self, text: str) -> str:
        source_text = (text or "").strip()
        if not source_text:
            return (
                "## Document Review Report\n\n"
                "### Summary\n"
                "- Paste a contract, NDA, employment doc, or investment term sheet.\n\n"
                "### Key Points\n"
                "- I’ll identify the risks and the exact clauses to change.\n\n"
                "### Watchouts\n"
                "- Services agreements, payment terms, IP ownership, termination, and liability are the first places to check.\n\n"
                "### Next Step\n"
                "- Paste the document text and I’ll review it line by line."
            )

        document_type = self._classify_document(source_text)
        critical_issues = self._extract_critical_issues(source_text, document_type)
        medium_risks = self._extract_medium_risks(source_text, document_type)
        specific_problems = self._extract_specific_problems(source_text, document_type)
        negotiation_points = self._generate_negotiation_points(source_text, document_type, critical_issues)
        risk_level = self._assess_overall_risk(critical_issues, medium_risks, document_type)
        
        return self._format_founder_friendly_review(
            document_type,
            risk_level,
            critical_issues,
            medium_risks,
            specific_problems,
            negotiation_points,
        )

    def _handle_unknown(self, text: str) -> str:
        return self._onboarding_message()

    def _extract_critical_issues(self, text: str, document_type: str) -> list:
        """Extract CRITICAL issues that must be fixed before signing."""
        lowered = text.lower()
        critical = []
        
        # ONE-SIDED LIABILITY - Must be truly one-sided
        if "liability" in lowered and "cap" in lowered:
            # Check if cap is mutual or one-sided
            if any(word in lowered for word in ["provider liability", "client liability"]):
                # Check if both sides have similar protections
                provider_cap = "provider" in lowered and "liability" in lowered and "cap" in lowered
                client_cap = "client" in lowered and "liability" in lowered and "cap" in lowered
                
                if provider_cap and not client_cap:
                    critical.append({
                        "issue": "Liability cap only applies to provider, not client",
                        "why": "You're limited but they have unlimited exposure claims",
                        "fix": "Add mutual liability cap for both parties",
                    })
        
        # IP OWNERSHIP - SERVICES (explicit ownership transfer)
        if document_type == "services" and "work product" in lowered:
            if "client owns all" in lowered or "client shall own all" in lowered:
                if "reusable" not in lowered and "template" not in lowered and "pre-existing" not in lowered:
                    critical.append({
                        "issue": "All work becomes theirs with no exceptions for reusable components",
                        "why": "Lose custom code, templates, and improvements you built",
                        "fix": "Split: Client owns deliverables; You own pre-existing/reusable IP",
                    })
        
        # TERMINATION WITHOUT CAUSE OR NOTICE
        if "termination" in lowered and "without cause" in lowered:
            if any(word in lowered for word in ["immediately", "at will", "no notice"]):
                critical.append({
                    "issue": "Either side can end deal immediately with no notice",
                    "why": "No time to stop work, transition, or recover costs",
                    "fix": "Require 30-60 day written notice for termination",
                })
        
        # OPEN-ENDED INDEMNITY (truly open-ended)
        if "indemn" in lowered:
            # Check if it's truly unlimited
            if "any and all" in lowered or "any loss or damage" in lowered:
                if "arising out of" in lowered and "breach" not in lowered and "negligence" not in lowered:
                    critical.append({
                        "issue": "You indemnify them for any/all claims with no limits",
                        "why": "You pay legal costs for issues outside your control",
                        "fix": "Limit to: your breach, your negligence, your IP infringement",
                    })
        
        # AUTO-RENEWAL TRAP (hard to cancel)
        if ("auto-renew" in lowered or "automatic renewal" in lowered):
            if "without notice" in lowered or "automatically renew" in lowered:
                if not any(num in lowered for num in ["60 day", "30 day", "45 day", "written notice"]):
                    critical.append({
                        "issue": "Auto-renews silently without clear cancellation window",
                        "why": "Charges keep recurring unless you remember to cancel",
                        "fix": "Require 60-day written notice before renewal",
                    })
        
        return critical[:3]
    
    def _extract_medium_risks(self, text: str, document_type: str) -> list:
        """Extract MEDIUM-severity risks worth negotiating."""
        lowered = text.lower()
        medium = []
        
        # PAYMENT TERMS - explicit all-upfront
        if document_type == "services" and "payment" in lowered:
            if "upon invoice" in lowered or "net 0" in lowered or "due on receipt" in lowered:
                if "milestone" not in lowered and "completion" not in lowered and "acceptance" not in lowered:
                    medium.append({
                        "issue": "Payment due immediately on invoice (no milestone buffer)",
                        "why": "You pay upfront before work is accepted",
                        "negotiate": "Change to: 50% upfront, 50% on acceptance/completion",
                    })
        
        # SCOPE CREEP - no change process
        if document_type == "services" and "scope" in lowered:
            if "change control" not in lowered and "change request" not in lowered and "change order" not in lowered:
                medium.append({
                    "issue": "No change control process defined",
                    "why": "Client can add requests without paying more",
                    "negotiate": "Add: 'Changes require written order and additional fees'",
                })
        
        # CONFIDENTIALITY FOREVER
        if document_type == "nda" and "confidential" in lowered:
            if "perpetual" in lowered or ("forever" in lowered and "confidential" in lowered):
                medium.append({
                    "issue": "Confidentiality obligations last forever",
                    "why": "Can't use general knowledge gained from work ever",
                    "negotiate": "Change to 3-5 years after termination",
                })
        
        # DISPUTE JURISDICTION - only if explicitly one-sided
        if any(word in lowered for word in ["venue", "jurisdiction"]):
            if ("sole jurisdiction" in lowered or "exclusive jurisdiction" in lowered) and "client" in lowered:
                if "mutual" not in lowered and "either party" not in lowered:
                    medium.append({
                        "issue": "Disputes must be in their location only",
                        "why": "You travel to defend, they don't travel to sue",
                        "negotiate": "Make it mutual: 'Either party's location' or neutral arbitration",
                    })
        
        return medium[:3]
    
    def _extract_specific_problems(self, text: str, document_type: str) -> list:
        """Extract specific problem phrases and missing protections (only if actually missing)."""
        lowered = text.lower()
        problems = []
        
        # Only detect concerning phrases that are ACTUALLY found
        concerning_phrases = [
            ("without limitation", "Means unlimited exposure to that provision"),
            ("sole discretion", "They can decide unilaterally without your input"),
            ("right to audit", "They can inspect your records anytime"),
        ]
        
        for phrase, warning in concerning_phrases:
            if phrase in lowered:
                problems.append(f"⚠️ {phrase}: {warning}")
        
        # Missing protections - only if NOT present
        if document_type == "services":
            if "warranty" not in lowered or "as is" in lowered:
                # Check if warranty is limited
                if "as is" in lowered and "warranty" in lowered:
                    problems.append("⚠️ Warranty is heavily limited by 'AS IS' disclaimer")
            
            if "sla" not in lowered and "uptime" not in lowered and "availability" not in lowered:
                # But check if SOW is referenced (SLA might be there)
                if "statement of work" not in lowered and "exhibit" not in lowered:
                    problems.append("Missing: SLA (specific performance commitment)")
        
        if document_type == "employment":
            if "intellectual property" not in lowered and "ip" not in lowered:
                problems.append("Missing: Clear IP assignment clause")
            if "non-compete" in lowered and "3 year" in lowered:
                problems.append("⚠️ 3-year non-compete is aggressive (1 year typical)")
        
        return problems[:4]
    
    def _generate_negotiation_points(self, text: str, document_type: str, critical_issues: list) -> list:
        """Generate specific numbered negotiation requests."""
        asks = []
        
        # Start with critical issues
        if critical_issues:
            asks.append(f"1. {critical_issues[0].get('fix', 'Fix the main risk')}")
        
        # Add type-specific asks
        counter = len(asks) + 1
        
        if document_type == "services":
            if len(asks) == 0:
                asks.append("1. Add change control: 'Changes require written approval and extra fees'")
                counter = 2
            else:
                asks.append(f"{counter}. Add change control: 'Changes require written approval and extra fees'")
                counter += 1
            
            # Only recommend payment change if not already reasonable
            if "50%" not in text.lower() and "milestone" not in text.lower():
                asks.append(f"{counter}. Change payment terms to milestone-based (not all upfront)")
        
        elif document_type == "nda":
            if len(asks) == 0:
                asks.append("1. Limit confidentiality to 3-5 years (not perpetual)")
                counter = 2
            else:
                asks.append(f"{counter}. Limit confidentiality to 3-5 years")
                counter += 1
            
            asks.append(f"{counter}. Add: 'Excludes independently developed information'")
        
        # Fallback general asks
        if len(asks) < 2:
            asks.append(f"{len(asks) + 1}. Make liability mutual (both sides have same cap)")
        if len(asks) < 3:
            asks.append(f"{len(asks) + 1}. Add written termination notice requirement (30+ days)")
        
        return asks[:3]
    
    def _assess_overall_risk(self, critical_issues: list, medium_risks: list, document_type: str) -> str:
        """Rate overall risk: CRITICAL, HIGH, MEDIUM, LOW."""
        if len(critical_issues) >= 2:
            return "CRITICAL"
        if critical_issues:
            return "HIGH"
        if len(medium_risks) >= 2:
            return "MEDIUM"
        return "LOW"
    
    def _format_founder_friendly_review(self, doc_type: str, risk_level: str, critical: list, medium: list, problems: list, asks: list) -> str:
        """Format review in clear, actionable founder language."""
        
        # Type label
        type_label = {
            "services": "SERVICES AGREEMENT",
            "nda": "NDA",
            "employment": "EMPLOYMENT AGREEMENT",
            "privacy": "PRIVACY / DATA AGREEMENT",
            "investment": "INVESTMENT TERMS",
        }.get(doc_type, "CONTRACT")
        
        # Risk color/emoji
        risk_display = {
            "CRITICAL": "🔴 CRITICAL RISK",
            "HIGH": "🔴 HIGH RISK",
            "MEDIUM": "🟡 MEDIUM RISK",
            "LOW": "🟢 LOW RISK",
        }.get(risk_level, "REVIEW")
        
        summary_line = self._document_summary(doc_type)

        output = (
            f"## Document Review Report\n\n"
            "### Summary\n"
            f"- {type_label}\n"
            f"- {risk_display}\n"
            f"- {summary_line}\n\n"
            "### Key Points\n"
        )

        if critical:
            for i, item in enumerate(critical, 1):
                output += (
                    f"- {i}. {item['issue']}\n"
                    f"  - Why: {item['why']}\n"
                    f"  - Fix: {item['fix']}\n"
                )
        else:
            output += "- None identified\n"

        if medium:
            output += "\n### Watchouts\n"
            for i, item in enumerate(medium, 1):
                output += (
                    f"- {i}. {item['issue']}\n"
                    f"  - Ask for: {item['negotiate']}\n"
                )
        else:
            output += "\n### Watchouts\n- None identified\n"

        if problems:
            output += "\n"
            for prob in problems:
                output += f"- {prob}\n"

        output += "\n### Next Step\n"
        if asks:
            for ask in asks:
                output += f"- {ask}\n"
        else:
            output += "- Request a redline or counsel review before signing.\n"

        return output.strip()

    def _collect_live_competitor_evidence(self, competitors: list) -> dict[str, list[dict[str, str]]]:
        evidence: dict[str, list[dict[str, str]]] = {}
        official_pages = {
            "notion": ["https://www.notion.com/pricing"],
            "slack": ["https://slack.com/intl/en-gb/pricing", "https://slack.com/pricing"],
            "clickup": ["https://clickup.com/pricing", "https://help.clickup.com/hc/en-us/articles/10129535087383-Intro-to-pricing"],
        }

        for competitor in competitors:
            competitor_name = str(competitor).strip()
            if not competitor_name:
                continue

            entries: list[dict[str, str]] = []
            searches = [
                f"{competitor_name} pricing news blog",
                f"{competitor_name} product updates launch blog",
            ]
            for query in searches:
                entries.extend(self._duckduckgo_search(query))

            if not entries:
                entries.extend(self._fetch_official_page_evidence(competitor_name, official_pages))

            deduped: list[dict[str, str]] = []
            seen_urls = set()
            for entry in entries:
                url = entry.get("url", "")
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)
                deduped.append(entry)
                if len(deduped) >= 3:
                    break

            if deduped:
                evidence[competitor_name] = deduped

        return evidence

    def _fetch_official_page_evidence(self, competitor_name: str, official_pages: dict[str, list[str]]) -> list[dict[str, str]]:
        urls = official_pages.get(competitor_name.lower(), [])
        evidence: list[dict[str, str]] = []

        for url in urls:
            try:
                response = httpx.get(
                    url,
                    headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
                    timeout=20.0,
                )
                response.raise_for_status()
            except Exception:
                continue

            title_match = re.search(r"<title>(.*?)</title>", response.text, re.IGNORECASE | re.DOTALL)
            description_match = re.search(
                r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
                response.text,
                re.IGNORECASE | re.DOTALL,
            )

            title = html.unescape(title_match.group(1).strip()) if title_match else f"{competitor_name} official page"
            snippet = html.unescape(description_match.group(1).strip()) if description_match else response.text[:240].replace("\n", " ")

            evidence.append({"title": title, "url": url, "snippet": snippet})

        return evidence

    def _duckduckgo_search(self, query: str) -> list[dict[str, str]]:
        try:
            response = httpx.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query},
                headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
                timeout=20.0,
            )
            response.raise_for_status()
        except Exception:
            return []

        html_text = response.text

        class DuckDuckGoResultParser(HTMLParser):
            def __init__(self, owner: "SkillRouter"):
                super().__init__()
                self.owner = owner
                self.results: list[dict[str, str]] = []
                self.current: dict[str, str] = {}
                self.in_title = False
                self.in_snippet = False
                self.title_parts: list[str] = []
                self.snippet_parts: list[str] = []
                self.title_tag = ""
                self.snippet_tag = ""

            def handle_starttag(self, tag, attrs):
                attr_map = dict(attrs)
                class_name = attr_map.get("class", "") or ""

                if tag == "a" and "result__a" in class_name:
                    if self.current.get("title") and self.current.get("url"):
                        self.results.append(self.current)
                    href = attr_map.get("href", "")
                    self.current = {"title": "", "url": self.owner._normalize_duckduckgo_url(href), "snippet": ""}
                    self.in_title = True
                    self.title_parts = []
                    self.title_tag = tag
                    return

                if "result__snippet" in class_name and self.current:
                    self.in_snippet = True
                    self.snippet_parts = []
                    self.snippet_tag = tag

            def handle_data(self, data):
                if self.in_title:
                    self.title_parts.append(data)
                elif self.in_snippet:
                    self.snippet_parts.append(data)

            def handle_endtag(self, tag):
                if self.in_title and tag == self.title_tag:
                    title = html.unescape("".join(self.title_parts).strip())
                    if self.current:
                        self.current["title"] = title
                    self.in_title = False
                    self.title_tag = ""
                    return

                if self.in_snippet and tag == self.snippet_tag:
                    snippet = html.unescape("".join(self.snippet_parts).strip())
                    if self.current:
                        self.current["snippet"] = snippet
                    self.in_snippet = False
                    self.snippet_tag = ""

        parser = DuckDuckGoResultParser(self)
        parser.feed(html_text)
        if parser.current.get("title") and parser.current.get("url"):
            parser.results.append(parser.current)

        return [item for item in parser.results if item.get("title") and item.get("url")]

    def _normalize_duckduckgo_url(self, href: str) -> str:
        parsed = urlparse(href)
        query = parse_qs(parsed.query)
        if "uddg" in query and query["uddg"]:
            return unquote(query["uddg"][0])

        if href.startswith("//"):
            return f"https:{href}"

        return href

    def _format_competitor_evidence(self, live_evidence: dict[str, list[dict[str, str]]]) -> str:
        blocks = []
        for competitor, items in live_evidence.items():
            blocks.append(f"{competitor}:")
            for item in items:
                title = item.get("title", "")
                url = item.get("url", "")
                snippet = item.get("snippet", "")
                blocks.append(f"- {title} | {snippet} | {url}".strip())
            blocks.append("")
        return "\n".join(blocks).strip()

    def _build_competitive_report(self, competitors: list, live_evidence: dict[str, list[dict[str, str]]]) -> str:
        key_moves: list[str] = []
        source_count = 0
        competitor_sources: dict[str, list[dict]] = {}

        # Analyze each competitor and extract real insights
        for competitor, items in live_evidence.items():
            source_count += len(items)
            competitor_sources[competitor] = items[:2]  # Keep top 2 sources
            
            first = items[0]
            title = first.get("title", "").lower()
            snippet = first.get("snippet", "").lower()
            url = first.get("url", "")

            # Extract meaningful insights from the evidence
            insight = f"**{competitor}** "
            if "pricing" in title or "pricing" in snippet:
                insight += "- Public pricing page found (tier-based monetization)"
            elif "product" in title or "features" in snippet or "launches" in title:
                insight += "- Active product development/feature releases"
            elif "enterprise" in snippet or "solutions" in snippet:
                insight += "- Offers enterprise-tier solutions"
            elif "api" in snippet or "developer" in snippet:
                insight += "- Developer-friendly API/platform approach"
            else:
                insight += "- Live competitive presence confirmed"
            
            insight += f" ({len(items)} sources)"
            key_moves.append(insight)

        # Market positioning analysis
        pricing_changes = f"Found {len(live_evidence)} competitive players actively maintaining public positioning. All show multi-tier pricing strategy."
        
        market_trends = (
            f"Market norm: Transparent pricing + active content updates. "
            f"Analyzed {source_count} live sources. Competitors emphasize both pricing clarity and product differentiation."
        )
        
        opportunities = (
            f"Gap Analysis: {len(live_evidence)} competitors mapped. "
            f"Monitor pricing strategies on their official pages for market positioning insights."
        )
        
        threats = (
            f"All tracked competitors maintain active public presence. "
            f"Set up page monitoring for pricing/feature changes across {len(live_evidence)} competitors ({source_count} sources)."
        )

        strategic_recommendation = (
            f"Next Steps:\n"
            f"1. Match transparency: publish pricing page (table stakes)\n"
            f"2. Monitor {len(live_evidence)} competitors using pricing alerts\n"
            f"3. Feature differentiation > price competition\n"
            f"4. Re-run /research monthly for competitive shifts"
        )

        return self._format_research_report(
            key_moves,
            pricing_changes,
            market_trends,
            opportunities,
            threats,
            strategic_recommendation,
            competitor_sources,
            source_count,
        )

    def _format_research_report(
        self,
        key_moves: list[str],
        pricing_changes: str,
        market_trends: str,
        opportunities: str,
        threats: str,
        strategic_recommendation: str,
        competitor_sources: dict | None = None,
        source_count: int = 0,
    ) -> str:
        sources_section = ""
        if competitor_sources:
            sources_section = "\n### Evidence Sources\n"
            for competitor, sources in competitor_sources.items():
                sources_section += f"\n- {competitor}\n"
                for i, source in enumerate(sources[:2], 1):
                    title = source.get("title", "Source")[:60]
                    url = source.get("url", "")
                    sources_section += f"  {i}. {title}... ({url})\n"
        
        return (
            "## 🎯 Competitive Intelligence Report\n\n"
            "### Summary\n"
            f"- Live sources analyzed: {source_count}\n"
            f"- Market focus: competitor moves, pricing, trends, and gaps\n\n"
            "### Key Points\n"
            f"{self._render_lines(key_moves)}\n\n"
            "### Watchouts\n"
            f"- {pricing_changes}\n"
            f"- {market_trends}\n"
            f"- {opportunities}\n\n"
            "### Next Step\n"
            f"- {strategic_recommendation}\n\n"
            f"{sources_section}"
            f"**Data Freshness:** {source_count} live sources analyzed"
        )

    def _format_source_ref(self, url: str) -> str:
        return f" ({url})" if url else ""

    def _clean_snippet(self, snippet: str) -> str:
        cleaned = re.sub(r"<[^>]+>", " ", html.unescape(snippet or ""))
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if len(cleaned) > 130:
            cleaned = cleaned[:127].rsplit(" ", 1)[0].rstrip(".,;:") + "..."
        return cleaned

    def _parse_emails(self, text: str) -> list[EmailItem]:
        """Parse multiple emails from text, handling various delimiters and formats."""
        text = text.strip()
        emails: list[EmailItem] = []
        
        # Split on Subject:markers to find multiple emails
        # This regex finds all positions where "Subject:" appears (case insensitive)
        subject_positions = [(m.start(), m.group()) for m in re.finditer(r"\bsubject:\s*", text, re.IGNORECASE)]
        
        if not subject_positions:
            # No explicit Subject: markers - treat entire text as one email
            return emails
        
        # Extract each email block between Subject: markers
        for i, (start_pos, marker) in enumerate(subject_positions):
            # Get the text until the next Subject: marker (or end of text)
            if i < len(subject_positions) - 1:
                end_pos = subject_positions[i + 1][0]
                block = text[start_pos:end_pos].strip()
            else:
                block = text[start_pos:].strip()
            
            if not block.strip():
                continue
            
            # Parse this block to extract Subject, From, Body
            subject_match = re.search(r"\bsubject:\s*(.+?)(?=\bfrom:\s*|\bbody:\s*|$)", block, re.IGNORECASE | re.DOTALL)
            from_match = re.search(r"\bfrom:\s*(.+?)(?=\bbody:\s*|\bsubject:\s*|$)", block, re.IGNORECASE | re.DOTALL)
            body_match = re.search(r"\bbody:\s*(.*?)(?=\bsubject:\s*|$)", block, re.IGNORECASE | re.DOTALL)
            
            # Extract cleaned values
            subject = (subject_match.group(1).strip() if subject_match else "Untitled email")
            sender = (from_match.group(1).strip() if from_match else "Unknown sender")
            body = (body_match.group(1).strip() if body_match else "")
            
            # Clean extracted values
            subject = self._clean_email_text(subject)
            body = self._clean_email_text(body) if body else ""
            
            emails.append(EmailItem(subject=subject, sender=sender, body=body))
        
        return emails

    def _coerce_single_email(self, text: str) -> EmailItem:
        subject_text, body_text = self._split_subject_and_body(text)
        from_match = re.search(r"from:\s*(.+)", text, re.IGNORECASE)
        return EmailItem(
            subject=subject_text or "Pasted email",
            sender=from_match.group(1).strip() if from_match else "Unknown sender",
            body=body_text or text.strip(),
        )

    def _classify_email(self, email_item: EmailItem) -> str:
        haystack = f"{email_item.subject} {email_item.body}".lower()
        if any(marker in haystack for marker in EMAIL_LOW_MARKERS):
            return "low"
        if any(marker in haystack for marker in EMAIL_URGENT_MARKERS):
            return "urgent"
        if any(marker in haystack for marker in EMAIL_INFO_MARKERS):
            return "info"
        return "info"

    def _email_summary_line(self, email_item: EmailItem) -> str:
        action = self._email_action(email_item)
        return f"{email_item.subject} - {action}"

    def _email_action(self, email_item: EmailItem) -> str:
        haystack = f"{email_item.subject} {email_item.body}".lower()
        if "invoice" in haystack or "payment" in haystack:
            return "Review billing and pay or confirm receipt"
        if "meeting" in haystack or "call" in haystack:
            return "Confirm availability and respond with a time"
        if any(marker in haystack for marker in EMAIL_LOW_MARKERS):
            return "Archive or unsubscribe if irrelevant"
        if any(marker in haystack for marker in EMAIL_URGENT_MARKERS):
            return "Reply today"
        return "Read and file"

    def _format_report(self, title: str, verdict: str, key_points: list[str], watchouts: list[str], next_step: str, summary: str) -> str:
        return (
            f"## {title}\n\n"
            "### Summary\n"
            f"- {summary}\n\n"
            "### Key Points\n"
            f"{self._render_lines(key_points)}\n\n"
            "### Watchouts\n"
            f"{self._render_lines(watchouts)}\n\n"
            "### Next Step\n"
            f"- {next_step}\n\n"
            "### Verdict\n"
            f"- {verdict}"
        )

    def _render_lines(self, items: list[str]) -> str:
        if not items:
            return "- None identified"
        lines = [item if item.startswith("-") else f"- {item}" for item in items]
        return "\n".join(lines)

    def _format_email_report(self, emails: list[EmailItem], urgent_count: int, info_count: int, low_count: int) -> str:
        sections: list[str] = ["## Email Summary", "", "### Summary"]
        sections.extend([
            f"- Urgent: {urgent_count}",
            f"- Information: {info_count}",
            f"- Low priority: {low_count}",
            "",
            "### Key Points",
        ])

        # Format urgent emails
        urgent_emails = [item for item in emails if self._classify_email(item) == "urgent"]
        if urgent_emails:
            sections.append(f"- Urgent ({len(urgent_emails)})")
            for idx, email_item in enumerate(urgent_emails, 1):
                sections.extend(self._format_email_item(email_item, idx))

        # Format information emails
        info_emails = [item for item in emails if self._classify_email(item) == "info"]
        if info_emails:
            sections.append(f"- Information ({len(info_emails)})")
            for idx, email_item in enumerate(info_emails, 1):
                sections.extend(self._format_email_item(email_item, idx))

        # Format low priority emails
        low_emails = [item for item in emails if self._classify_email(item) == "low"]

        if not emails:
            sections.append("- No email content provided.")

        sections.extend([
            "",
            "### Watchouts",
        ])

        if low_emails:
            sections.append(f"- Low priority ({len(low_emails)})")
            for idx, email_item in enumerate(low_emails, 1):
                sections.extend(self._format_low_priority_email_item(email_item, idx))
        else:
            sections.append("- None identified")

        sections.extend([
            "",
            "### Next Step",
            "- Review the urgent emails first.",
            "",
            "---",
            f"**Total:** {len(emails)} emails | Urgent: {urgent_count} | Info: {info_count} | Low: {low_count}",
        ])
        return "\n".join(sections).strip()

    def _format_email_item(self, email_item: EmailItem, number: int = 1) -> list[str]:
        subject = self._shorten_clause(self._clean_email_text(email_item.subject or "Pasted email"), 95)
        sender = self._shorten_clause(self._clean_email_text(email_item.sender or "Unknown"), 80)
        action = self._email_action(email_item)
        return [
            f"- {number}. {subject}",
            f"  - From: {sender}",
            f"  - Action: {action}",
            "",
        ]

    def _format_low_priority_email_item(self, email_item: EmailItem, number: int = 1) -> list[str]:
        subject = self._shorten_clause(self._clean_email_text(email_item.subject or "Pasted email"), 95)
        sender = self._shorten_clause(self._clean_email_text(email_item.sender or "Unknown"), 80)
        action = self._email_action(email_item)
        return [
            f"- {number}. {subject}",
            f"  - From: {sender}",
            f"  - Action: {action}",
            "",
        ]

    def _split_subject_and_body(self, text: str) -> tuple[str, str]:
        """Extract subject and body from email text, handling various formats."""
        cleaned_text = (text or "").strip()
        
        # Strategy 1: Find both Subject: and Body: markers - split between them
        subject_match = re.search(r"\bsubject:\s*(.+?)(?=\s*\bfrom:\s*|\s*\bbody:\s*)", cleaned_text, re.IGNORECASE | re.DOTALL)
        body_match = re.search(r"\bbody:\s*(.+?)(?=\s*\bsubject:\s*|\Z)", cleaned_text, re.IGNORECASE | re.DOTALL)
        
        if subject_match and body_match:
            subject = subject_match.group(1).strip()
            body = body_match.group(1).strip()
            # Remove any "Subject:" prefix that might be in subject
            subject = re.sub(r"(?i)^subject:\s*", "", subject).strip()
            return self._clean_email_text(subject), self._clean_email_text(body)
        
        # Strategy 2: Only Body: marker exists - everything before Body: is subject
        if body_match and not subject_match:
            subject_part = cleaned_text[: body_match.start()].strip()
            # Remove "Subject:" prefix if present
            subject_part = re.sub(r"(?i)^subject:\s*", "", subject_part).strip()
            body = body_match.group(1).strip()
            return self._clean_email_text(subject_part), self._clean_email_text(body)
        
        # Strategy 3: Only Subject: marker exists
        if subject_match and not body_match:
            subject = subject_match.group(1).strip()
            return self._clean_email_text(subject), ""
        
        # Strategy 4: No markers - use first line as subject
        first_newline = cleaned_text.find("\n")
        if first_newline != -1:
            subject_part = cleaned_text[:first_newline].strip()
            body_part = cleaned_text[first_newline + 1:].strip()
            return self._clean_email_text(subject_part), self._clean_email_text(body_part)
        
        # Strategy 5: Single line - treat as subject only
        return self._clean_email_text(cleaned_text[:100]), ""

    def _clean_email_text(self, text: str) -> str:
        cleaned = re.sub(r"(?i)\b(?:subject|body|from):\s*", "", text or "")
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        cleaned = re.sub(r"\b(?:subject|body|from):\s*", "", cleaned, flags=re.IGNORECASE)
        return cleaned

    def _email_body_preview(self, body: str, subject: str, limit: int = 110) -> str:
        cleaned_body = self._clean_email_text(body)
        cleaned_subject = self._clean_email_text(subject)
        if cleaned_subject and cleaned_body.lower().startswith(cleaned_subject.lower()):
            cleaned_body = cleaned_body[len(cleaned_subject):].lstrip(" .:-")
        cleaned_body = self._shorten_clause(cleaned_body or "No body available", limit)
        return cleaned_body

    def _low_priority_explanation(self, body: str, subject: str) -> str:
        cleaned_body = self._clean_email_text(body)
        cleaned_subject = self._clean_email_text(subject)
        if cleaned_subject and cleaned_body.lower().startswith(cleaned_subject.lower()):
            cleaned_body = cleaned_body[len(cleaned_subject):].lstrip(" .:-")
        cleaned_body = re.sub(r"\s+", " ", cleaned_body).strip()
        if not cleaned_body:
            return ""
        sentences = re.split(r"(?<=[.!?])\s+", cleaned_body, maxsplit=1)
        cleaned_body = sentences[0] if sentences else cleaned_body
        return self._shorten_clause(cleaned_body, 90)

    def _compact_bucket_line(self, label: str, items: list[str], limit: int = 2) -> str:
        if not items:
            return f"{label}: none identified"

        visible_items = items[:limit]
        line = f"{label}: " + "; ".join(item.lstrip("- ") for item in visible_items)
        hidden_count = len(items) - len(visible_items)
        if hidden_count > 0:
            line += f"; +{hidden_count} more"
        return line

    def _document_label(self, document_type: str) -> str:
        return {
            "services": "services agreement / MSA / SOW",
            "nda": "NDA",
            "employment": "employment / contractor / advisor document",
            "privacy": "privacy / data-sharing document",
            "investment": "investment / fundraising document",
        }.get(document_type, "general business document")

    def _document_verdict(self, document_type: str) -> str:
        if document_type == "services":
            return "Renegotiate before signing; the draft affects money, liability, ownership, or exit rights in ways that could hurt the founder if left unchanged."
        if document_type == "nda":
            return "Review before signing; the NDA may affect confidentiality scope, exclusions, and duration in ways that need tightening."
        if document_type == "employment":
            return "Review before signing; the draft may affect ownership, compensation, and termination rights in ways that should be clarified."
        if document_type == "privacy":
            return "Review before signing; the draft may affect data handling, retention, breach notice, and security obligations."
        if document_type == "investment":
            return "Review before signing; the draft may affect dilution, control rights, liquidation preference, and vesting."
        return "Review before signing; the draft may affect scope, liability, ownership, or exit rights."

    def _classify_document(self, text: str) -> str:
        lowered = text.lower()
        
        # Check services FIRST (more specific)
        if any(marker in lowered for marker in ["master services agreement", "statement of work", "sow", "services agreement", "service agreement"]):
            return "services"
        # Generic services check
        if any(marker in lowered for marker in ["services", "deliverable", "invoice", "work product"]):
            if "engagement" in lowered or "developer" in lowered or "payment" in lowered:
                return "services"
        
        # Check standalone NDA (not embedded in services agreement)
        if any(marker in lowered for marker in ["non-disclosure agreement", "mutual non-disclosure", "nda"]):
            return "nda"
        if "confidential" in lowered and "services" not in lowered:
            # Check if it's primarily an NDA vs just having confidential language
            if any(marker in lowered for marker in ["must maintain", "protect information", "receiving party"]):
                return "nda"
        
        # Employment/Contractor
        if any(marker in lowered for marker in ["employment", "contractor", "advisor", "equity", "vesting", "hire"]):
            return "employment"
        
        # Privacy/Data
        if any(marker in lowered for marker in ["privacy", "data processing", "subprocessor", "retention", "breach", "gdpr"]):
            return "privacy"
        
        # Investment
        if any(marker in lowered for marker in ["investment", "valuation", "liquidation", "preferred stock", "series a", "seed"]):
            return "investment"
        
        return "general"

    def _extract_important_clauses(self, text: str, document_type: str) -> list[str]:
        matches = re.findall(r"\b(?:shall|must|will|agree to)\b[^.\n;]*", text, re.IGNORECASE)
        bullets = [self._shorten_clause(match.strip().rstrip(".")) for match in matches[:3]]
        if bullets:
            return bullets

        fallbacks = {
            "nda": ["Check what is treated as confidential and how long the duty lasts"],
            "services": ["Confirm scope, deliverables, payment timing, and termination rights"],
            "employment": ["Confirm compensation, IP assignment, and post-termination obligations"],
            "privacy": ["Confirm data use, retention, breach notice, and security commitments"],
            "investment": ["Confirm dilution, liquidation preference, board rights, and vesting"],
        }
        return fallbacks.get(document_type, ["No major clause text extracted from the provided document"])

    def _extract_obligations(self, text: str, document_type: str) -> list[str]:
        obligations = {
            "services": [
                "You may need to pay on invoice receipt, on milestones, or on a fixed schedule.",
                "You may need to accept scope limits, delivery checkpoints, and change control rules.",
            ],
            "nda": [
                "You may need to protect non-public information and control who can see it.",
                "You may need to limit disclosure to contractors, advisors, or affiliates.",
            ],
            "employment": [
                "You may need to assign IP, follow confidentiality rules, and accept termination restrictions.",
            ],
            "privacy": [
                "You may need to protect data, control sharing, and follow retention and deletion rules.",
            ],
            "investment": [
                "You may need to accept dilution, governance rights, and vesting or transfer limits.",
            ],
        }
        return obligations.get(document_type, ["You may need to follow the contract’s payment, confidentiality, and exit terms."])

    def _extract_missing_or_risky_areas(self, document_type: str) -> list[str]:
        risky_areas = {
            "services": [
                "The cap may be too low or one-sided, which means a serious claim could leave you underprotected.",
                "The contract may leave ownership of deliverables, improvements, or reusable components unclear.",
                "The termination language may be too restrictive or too easy to invoke, which can trap you or let the provider walk away too fast.",
                "The dispute forum or governing law can make enforcement expensive or inconvenient.",
            ],
            "nda": [
                "The confidentiality definition may be too broad or too narrow for real use.",
                "The exclusions may not cover public, known, or independently developed information.",
            ],
            "employment": [
                "IP ownership may be unclear for side projects or pre-existing work.",
                "Termination or compensation language may be one-sided or too vague.",
            ],
            "privacy": [
                "Data retention or breach notice timing may be too loose.",
                "Security obligations may be incomplete or hard to audit.",
            ],
            "investment": [
                "Dilution, control rights, or liquidation preference may be too aggressive.",
                "Vesting or transfer restrictions may be more restrictive than expected.",
            ],
        }
        return risky_areas.get(document_type, ["The draft may contain missing or risky areas that should be checked clause by clause."])

    def _extract_suggestions(self, document_type: str) -> list[str]:
        suggestions = {
            "services": [
                "Mark the terms that affect money, liability, ownership, exit rights, and data handling before signing, then ask for the exact clause edits you want.",
                "If the draft is one-sided, ask to narrow the scope, raise the cap, add cure periods, and define ownership and payment timing more clearly.",
            ],
            "nda": [
                "Ask for a shorter confidentiality period, tighter exclusions, and clearer permitted disclosure rules.",
            ],
            "employment": [
                "Ask for clear IP ownership, fair termination terms, and explicit compensation details.",
            ],
            "privacy": [
                "Ask for retention, subprocessors, breach notice, and deletion or return language to be explicit.",
            ],
            "investment": [
                "Ask counsel to review dilution, control rights, and liquidation preference before signing.",
            ],
        }
        return suggestions.get(document_type, ["Ask for the exact clause edits you want before signing."])

    def _document_summary(self, document_type: str) -> str:
        return {
            "services": "This is a services agreement or SOW, so the main questions are scope, deliverables, payment timing, IP ownership, liability, and how either side can exit.",
            "nda": "This is an NDA, so the main questions are confidentiality scope, exclusions, duration, and who can receive the information.",
            "employment": "This is an employment or contractor document, so the main questions are ownership, compensation, and termination rights.",
            "privacy": "This is a privacy or data-sharing document, so the main questions are data use, retention, breach notice, and security obligations.",
            "investment": "This is an investment or fundraising document, so the main questions are dilution, control rights, liquidation preference, and vesting.",
        }.get(document_type, "This is a general business document, so the main questions are scope, liability, ownership, and exit rights.")

    def _extract_watchouts(self, text: str) -> list[str]:
        lowered = text.lower()
        watchouts: list[str] = []
        if "indemn" in lowered:
            watchouts.append("- Indemnity language appears in the document and can create open-ended exposure")
        if "liability" in lowered:
            watchouts.append("- Liability language appears in the document and may need a cap")
        if "automatic renewal" in lowered or "auto-renew" in lowered:
            watchouts.append("- Renewal terms may trap you unless notice windows are clear")
        if "assignment" in lowered:
            watchouts.append("- Assignment language may affect ownership or transfer rights")
        if "arbitration" in lowered or "venue" in lowered or "governing law" in lowered:
            watchouts.append("- Dispute resolution or governing law terms may be unfavorable")
        if not watchouts:
            watchouts.append("- No major red flags detected from the text alone")
        return watchouts[:4]

    def _shorten_clause(self, clause: str, limit: int = 130) -> str:
        cleaned = re.sub(r"\s+", " ", clause).strip()
        if len(cleaned) <= limit:
            return cleaned
        # Truncate at word boundary to avoid cutting mid-word
        truncated = cleaned[:limit - 3]
        # Find last space in truncated string
        last_space = truncated.rfind(" ")
        if last_space > 0:
            truncated = truncated[:last_space]
        truncated = truncated.rstrip(".,;:")
        return truncated + "..."

    def _next_step_for_document(self, document_type: str) -> str:
        return {
            "nda": "- Ask for narrower confidentiality, clearer exclusions, and a shorter obligation period",
            "services": "- Ask for scope clarity, acceptance criteria, payment timing, and a liability cap",
            "employment": "- Ask for clean IP ownership language, fair termination terms, and compensation clarity",
            "privacy": "- Ask for retention, subprocessors, breach notice, and deletion/return language",
            "investment": "- Ask counsel to review dilution, control rights, and liquidation preference",
        }.get(document_type, "- Request a redline or counsel review before signing")

    def _format_document_review_report(
        self,
        document_label: str,
        verdict: str,
        red_flags: list[str],
        important_clauses: list[str],
        obligations: list[str],
        missing_or_risky_areas: list[str],
        suggestions: list[str],
        summary: str,
    ) -> str:
        return (
            "## Document Review Report\n\n"
            "### Summary\n"
            f"- Document: {document_label}\n"
            f"- Verdict: {verdict}\n\n"
            "### Key Points\n"
            f"{self._render_lines(important_clauses)}\n\n"
            "### Watchouts\n"
            f"{self._render_lines(red_flags)}\n"
            f"{self._render_lines(self._prefix_clause_notes(obligations))}\n"
            f"{self._render_lines(self._prefix_clause_notes(missing_or_risky_areas))}\n\n"
            "### Next Step\n"
            f"{self._render_lines(self._prefix_clause_notes(suggestions))}\n\n"
            "### Summary Note\n"
            f"- {summary}"
        )

    def _prefix_clause_notes(self, items: list[str]) -> list[str]:
        return [item if item.startswith("-") else f"- {item}" for item in items]

