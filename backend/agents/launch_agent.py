from backend.memory.brand_memory import brand_memory
from backend.memory.competitor_graph import competitor_graph

class LaunchAgent:
    def __init__(self):
        self.reasoning_log = []

    def evaluate_launch(self, brand, therapy_area):
        """
        Analyzes a new drug launch signal and recommends actions.
        """
        self.reasoning_log = []
        self.reasoning_log.append(f"Detected potential launch for brand: {brand} in {therapy_area}")
        
        # Check memory for historical activity
        mem = brand_memory.get_brand_summary(brand)
        if mem:
            self.reasoning_log.append(f"Historical data found: {len(mem['history'])} previous signals.")
        
        # Check competitors
        competitors = competitor_graph.get_competitors(brand)
        
        recommendations = []
        if any("LAUNCH" in h["signal"] for h in (mem["history"] if mem else [])):
             recommendations.append("Priority 1: Immediate GTM response required. Competitor is actively launching.")
        else:
             recommendations.append("Priority 2: Monitor pre-launch activities and physician engagement.")
             
        if competitors:
            recommendations.append(f"Warning: Involved in therapy areas shared with {', '.join(list(competitors.keys())[:2])}.")

        return {
            "agent": "LaunchAgent",
            "brand": brand,
            "therapy_area": therapy_area,
            "reasoning": self.reasoning_log,
            "recommendations": recommendations
        }

launch_agent = LaunchAgent()
