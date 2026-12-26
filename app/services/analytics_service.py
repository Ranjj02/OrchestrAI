from collections import Counter, defaultdict
from datetime import datetime

from app.database import research_collection


class AnalyticsService:
    @staticmethod
    def get_analytics():
        documents = list(research_collection.find())

        total_reports = len(documents)

        completed_reports = sum(
            1 for doc in documents
            if doc.get("status") == "completed"
        )

        failed_reports = sum(
            1 for doc in documents
            if doc.get("status") == "failed"
        )

        success_rate = (
            round((completed_reports / total_reports) * 100, 2)
            if total_reports
            else 0
        )

        confidence_values = []

        reports_over_time = defaultdict(int)

        industry_distribution = Counter()

        agent_execution = Counter()

        for doc in documents:

            result = doc.get("result", {})

            report = result.get("report", {})

            confidence = report.get("confidence")

            if confidence is not None:
                confidence_values.append(confidence)

            timestamp = doc.get("timestamp")

            if timestamp:
                try:
                    if isinstance(timestamp, datetime):
                        date = timestamp.strftime("%Y-%m-%d")
                    else:
                        date = str(timestamp)[:10]

                    reports_over_time[date] += 1
                except Exception:
                    pass

            # Agent execution counts
            if result.get("planner"):
                agent_execution["planner"] += 1

            agent_execution["research"] += len(
                result.get("research", [])
            )

            agent_execution["competitor"] += len(
                result.get("competitor", [])
            )

            agent_execution["risk"] += len(
                result.get("risk", [])
            )

            if result.get("report"):
                agent_execution["report"] += 1

            # Temporary industry extraction
            query = doc.get("query", "").lower()

            if "tesla" in query or "ev" in query or "battery" in query:
                industry_distribution["Automotive"] += 1

            elif "netflix" in query or "movie" in query or "gaming" in query:
                industry_distribution["Media"] += 1

            elif "bank" in query or "fintech" in query:
                industry_distribution["Finance"] += 1

            elif "health" in query or "hospital" in query:
                industry_distribution["Healthcare"] += 1

            else:
                industry_distribution["Other"] += 1

        average_confidence = (
            round(sum(confidence_values) / len(confidence_values), 2)
            if confidence_values
            else 0
        )

        return {
            "total_reports": total_reports,
            "completed_reports": completed_reports,
            "failed_reports": failed_reports,
            "success_rate": success_rate,
            "average_confidence": average_confidence,
            "reports_over_time": [
                {
                    "date": date,
                    "count": count,
                }
                for date, count in sorted(reports_over_time.items())
            ],
            "industry_distribution": [
                {
                    "name": name,
                    "count": count,
                }
                for name, count in industry_distribution.items()
            ],
            "agent_execution": dict(agent_execution),
        }