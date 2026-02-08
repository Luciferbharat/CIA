from backend.signals.momentum_tracker import momentum_tracker
from backend.memory.competitor_graph import competitor_graph

class GTMAgent:
    def __init__(self):
        pass

    def generate_recommendations(self, brand):
        """
        Generates GTM strategies based on momentum and competitor mapping.
        """
        momentum = momentum_tracker.get_weekly_momentum()
        competitors = competitor_graph.get_competitors(brand)
        
        is_spiking = brand in momentum["spikes"]
        
        reasoning = [f"Analyzing GTM for {brand}."]
        if is_spiking:
            reasoning.append(f"ALERT: {brand} mentions have spiked in the last 7 days.")
        
        actions = []
        if is_spiking:
            actions.append("Aggressive Physician Outreach: Counter the noise with clinical evidence data.")
            actions.append("Messaging Shift: Focus on safety profile vs competitor's new claims.")
        else:
            actions.append("Sustained Marketing: Maintain current share-of-voice.")
            
        if len(competitors) > 3:
            actions.append("Crowded Market Alert: Differentiation on pricing or patient support programs is critical.")

        return {
            "agent": "GTMAgent",
            "target_brand": brand,
            "reasoning": reasoning,
            "recommended_actions": actions
        }

gtm_agent = GTMAgent()
