import json
import logging
import os

logger = logging.getLogger(__name__)


class AirlineAnalyticsAssistant:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY")
        self.provider = self._detect_provider()
        self._client = None

    def _detect_provider(self) -> str:
        if os.getenv("OPENAI_API_KEY"):
            return "openai"
        if os.getenv("OPENROUTER_API_KEY"):
            return "openrouter"
        if os.getenv("GEMINI_API_KEY"):
            return "gemini"
        if os.getenv("GROQ_API_KEY"):
            return "groq"
        return "rule_based"

    @property
    def available(self) -> bool:
        return self.provider != "rule_based"

    def _build_context(self, kpis: dict, analysis: dict) -> str:
        context = f"""
AIRLINE DELAY INTELLIGENCE — ANALYSIS CONTEXT
==============================================
Overall Delay Rate: {kpis.get('delay_rate', 'N/A'):.1%}
Average Delay (min): {kpis.get('avg_delay', 'N/A'):.1f}
On-Time Performance: {kpis.get('on_time_performance', 'N/A'):.1%}
Cancellation Rate: {kpis.get('cancellation_rate', 'N/A'):.1%}
Estimated Revenue Loss: ${kpis.get('estimated_revenue_loss', 0):,.0f}
Total Flights Analyzed: {kpis.get('total_flights', 0):,}

Best Airline: {kpis.get('best_airline', 'N/A')}
Worst Airline: {kpis.get('worst_airline', 'N/A')}

Top Delay Causes: {analysis.get('top_delay_causes', 'N/A')}
Peak Delay Month: {analysis.get('peak_month', 'N/A')}
Most Delayed Route: {analysis.get('worst_route', 'N/A')}
"""
        return context

    def _rule_based_summary(self, kpis: dict, analysis: dict) -> dict:
        delay_rate = kpis.get("delay_rate", 0)
        avg_delay = kpis.get("avg_delay", 0)
        canc_rate = kpis.get("cancellation_rate", 0)
        best = kpis.get("best_airline", "unknown")
        worst = kpis.get("worst_airline", "unknown")

        severity = "low"
        if delay_rate > 0.30:
            severity = "critical"
        elif delay_rate > 0.20:
            severity = "high"
        elif delay_rate > 0.15:
            severity = "moderate"

        recommendations = []
        if delay_rate > 0.20:
            recommendations.append(
                "Prioritize schedule padding during peak hours (14:00–20:00) "
                "to absorb recurrent delays and improve on-time performance."
            )
        if canc_rate > 0.03:
            recommendations.append(
                "Investigate airlines with cancellation rates above 3% for "
                "fleet reliability and crew scheduling optimization."
            )
        recommendations.extend([
            (
                f"Benchmark operational practices of {best} across the industry "
                "to identify replicable efficiency gains."
            ),
            f"Conduct root-cause analysis on {worst} to address systemic delays.",
            "Implement real-time delay monitoring dashboards for airport operations teams.",
        ])

        summary = (
            f"Analysis of {kpis.get('total_flights', 0):,} flights reveals a "
            f"{severity} delay environment with {delay_rate:.1%} of flights "
            f"arriving more than 15 minutes late (avg delay: {avg_delay:.1f} min). "
            f"{best} leads in on-time performance while {worst} ranks lowest. "
            f"Cancellation rate stands at {canc_rate:.1%}. "
            f"Estimated revenue loss from delays: ${kpis.get('estimated_revenue_loss', 0):,.0f}."
        )

        return {
            "executive_summary": summary,
            "severity": severity,
            "recommendations": recommendations,
            "provider": "rule_based",
        }

    def _llm_summary(self, kpis: dict, analysis: dict) -> dict:
        if not self.available:
            return self._rule_based_summary(kpis, analysis)

        context = self._build_context(kpis, analysis)
        prompt = (
            "You are a Senior Airline Operations Analyst at a Fortune 500 consulting firm. "
            "Analyze the following real flight operations data and provide:\n"
            "1. An executive summary (2-3 paragraphs) identifying the most critical issues\n"
            "2. Three specific, data-driven business recommendations with expected impact\n"
            "3. A severity rating (low/moderate/high/critical)\n\n"
            f"DATA:\n{context}\n\n"
            "IMPORTANT: Base your analysis ONLY on the data provided. "
            "Do not generate generic airline advice. Be specific and quantitative. "
            "Return your response as JSON with keys: executive_summary, recommendations (list), severity."
        )

        try:
            if self.provider == "openai":
                import openai
                client = openai.OpenAI(api_key=self.api_key)
                resp = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                    response_format={"type": "json_object"},
                )
                result = json.loads(resp.choices[0].message.content)
            else:
                raise ValueError(f"Provider {self.provider} not implemented in this path")

            result["provider"] = self.provider
            logger.info("LLM analysis generated successfully via %s", self.provider)
            return result

        except Exception as exc:  # noqa: BLE001
            logger.warning("LLM analysis failed (%s), falling back to rule-based: %s", self.provider, exc)
            return self._rule_based_summary(kpis, analysis)

    def generate_summary(self, kpis: dict, analysis: dict) -> dict:
        return self._llm_summary(kpis, analysis)

    def answer_question(self, question: str, context: dict) -> str:
        if not self.available:
            return (
                "AI assistant is not available (no API key configured). "
                "Set OPENAI_API_KEY or another provider in .env to enable AI features."
            )

        context_str = json.dumps(context, indent=2, default=str)
        prompt = (
            f"You are an Airline Analytics AI assistant. Answer the following question "
            f"based ONLY on the provided data context.\n\n"
            f"DATA:\n{context_str}\n\n"
            f"QUESTION: {question}\n\n"
            f"Provide a concise, data-driven answer. If the data doesn't contain "
            f"enough information to answer, say so clearly."
        )

        try:
            if self.provider == "openai":
                import openai
                client = openai.OpenAI(api_key=self.api_key)
                resp = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2,
                )
                return resp.choices[0].message.content
        except Exception as exc:  # noqa: BLE001
            logger.warning("Question answering failed: %s", exc)
            return (
                "Unable to process question due to an API error. "
                "Falling back to rule-based processing."
            )

        return "AI response unavailable."

    def generate_report(self, kpis: dict, analysis: dict, ml_results: dict | None = None) -> str:
        summary = self.generate_summary(kpis, analysis)
        report_parts = [
            "# Airline Delay Intelligence — Automated Report\n",
            f"## Executive Summary\n{summary.get('executive_summary', 'N/A')}\n",
            f"**Severity Level:** {summary.get('severity', 'N/A').upper()}\n",
        ]

        if ml_results:
            best_model = max(
                ml_results.get("evaluation", []),
                key=lambda x: x.get("roc_auc", 0),
            )
            report_parts.append(
                f"\n## ML Performance\n"
                f"Best model: {best_model.get('model_name', 'N/A')} "
                f"(ROC-AUC: {best_model.get('roc_auc', 0):.3f}, "
                f"F1: {best_model.get('f1', 0):.3f})\n"
            )

        report_parts.append("\n## Recommendations\n")
        for i, rec in enumerate(summary.get("recommendations", []), 1):
            report_parts.append(f"{i}. {rec}\n")

        report_parts.append(f"\n---\n*Generated by Airline Delay Intelligence Platform | AI Provider: {summary.get('provider', 'rule_based')}*")
        return "\n".join(report_parts)
