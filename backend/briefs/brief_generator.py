import json
import os
from datetime import datetime
from fpdf import FPDF
from backend.signals.signal_classifier import signal_classifier
from backend.signals.momentum_tracker import momentum_tracker
from backend.memory.brand_memory import brand_memory
from backend.memory.competitor_graph import competitor_graph
from backend.agents.launch_agent import launch_agent
from backend.agents.gtm_agent import gtm_agent
from backend.agent.analytics_engine import analytics_engine
from backend.agent.alert_engine import alert_engine
from backend.config import config

class BriefGenerator:
    def __init__(self, briefs_dir="data/briefs"):
        self.briefs_dir = briefs_dir
        os.makedirs(self.briefs_dir, exist_ok=True)

    async def process_new_article(self, metadata, trigger_brief=True):
        """
        End-to-end pipeline triggered on new ingestion.
        """
        print(f"DEBUG: Processing new article: {metadata.get('title', 'Unknown')}", flush=True)
        # 1. Classify & Extract (Saves to data/signals/ folders)
        signals = signal_classifier.process_article(metadata)
        
        # 2. Update Memory
        entities = metadata.get("entities", {})
        brands = entities.get("brands", [])
        therapy_areas = entities.get("therapy_areas", [])
        
        for brand in brands:
            brand_memory.update_brand(brand, signals)
            for other_brand in brands:
                if brand != other_brand and therapy_areas:
                    competitor_graph.map_relationship(brand, other_brand, therapy_areas[0])
        
        # 3. Handle Alerts (Persisted to DB inside alert_engine)
        alert_engine.process_news(metadata)
        
        # 4. Generate Brief (Updates JSON and PDF) - ONLY if requested
        if trigger_brief:
            return self.generate_latest_brief()
        return None

    async def process_batch(self, items):
        """
        Processes a list of articles and triggers brief generation ONCE at the end.
        """
        print(f"DEBUG: Processing batch of {len(items)} articles...", flush=True)
        for i, item in enumerate(items):
            print(f"  [{i+1}/{len(items)}] Processing: {item.get('title', 'Unknown')[:50]}", flush=True)
            # Process each but don't regenerate brief yet
            await self.process_new_article(item, trigger_brief=False)
        
        print("DEBUG: Batch processing complete. Regenerating final Strategic Brief...", flush=True)
        return self.generate_latest_brief()

    def generate_latest_brief(self):
        momentum = momentum_tracker.get_weekly_momentum()
        analytics = analytics_engine.get_market_analytics()
        brand_momentum = analytics_engine.get_brand_momentum()
        
        brief = {
            "title": f"Pharma Market Intelligence Strategy Brief",
            "date": datetime.now().strftime('%Y-%m-%d'),
            "generated_at": datetime.now().isoformat(),
            "market_momentum": momentum,
            "analytics_summary": analytics,
            "brand_momentum": brand_momentum,
            "agent_actions": []
        }
        
        # Analyze top brands from momentum
        top_brands = [item['brand'] for item in analytics.get("competitive_edge", [])[:3]]
        
        for brand in top_brands:
            gtm_actions = gtm_agent.generate_recommendations(brand)
            brief["agent_actions"].append(gtm_actions)
            
            brand_mem = brand_memory.get_brand_summary(brand)
            if brand_mem and any("LAUNCH" in h["signal"] for h in brand_mem["history"]):
                launch_eval = launch_agent.evaluate_launch(brand, "General Pharma")
                brief["agent_actions"].append(launch_eval)
        
        # Save JSON
        latest_file = os.path.join(self.briefs_dir, "latest_brief.json")
        with open(latest_file, "w") as f:
            json.dump(brief, f, indent=4)
            
        # Generate PDF
        self.generate_pdf_report(brief)
            
        return brief

    def generate_pdf_report(self, brief):
        pdf = FPDF()
        pdf.add_page()
        
        # Title
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, brief["title"], ln=True, align="C")
        pdf.set_font("Arial", "I", 10)
        pdf.cell(0, 10, f"Generated at: {brief['generated_at']}", ln=True, align="C")
        pdf.ln(10)
        
        # 1. Executive Summary
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, "1. Executive Summary", ln=True)
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(0, 7, "This report provides an autonomous strategic overview of the pharmaceutical market based on real-time ingested signals. It synthesizes clinical trials, regulatory approvals, and pricing shifts into actionable intelligence.")
        pdf.ln(5)
        
        # 2. Market Analytics & Momentum
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, "2. Market Intelligence & Visual Analysis", ln=True)
        analytics = brief["analytics_summary"]
        pdf.set_font("Arial", "", 11)
        pdf.cell(0, 7, f"Total Market Signals Analyzed: {analytics.get('total_signals', 0)}", ln=True)
        pdf.ln(5)
        
        # Competitive Table
        pdf.set_font("Arial", "B", 12)
        pdf.cell(40, 7, "Brand", border=1)
        pdf.cell(40, 7, "Launches", border=1)
        pdf.cell(50, 7, "Advantage Score", border=1)
        pdf.cell(50, 7, "Disadvantage", border=1, ln=True)
        
        pdf.set_font("Arial", "", 10)
        for brand_item in analytics.get("competitive_edge", [])[:5]:
            pdf.cell(40, 7, brand_item["brand"], border=1)
            pdf.cell(40, 7, str(brand_item["launches"]), border=1)
            pdf.cell(50, 7, str(brand_item["advantage"]), border=1)
            pdf.cell(50, 7, str(brand_item["disadvantage"]), border=1, ln=True)
        pdf.ln(10)
        
        # 3. Strategic Recommendations
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, "3. Agent Insights & Recommendations", ln=True)
        pdf.set_font("Arial", "", 11)
        
        for action in brief["agent_actions"]:
            pdf.set_font("Arial", "B", 11)
            brand_name = action.get('brand', action.get('target_brand', 'Market'))
            pdf.cell(0, 7, f"Strategy for {brand_name}:", ln=True)
            pdf.set_font("Arial", "", 10)
            for rec in action.get("recommendations", action.get("recommended_actions", [])):
                pdf.multi_cell(0, 6, f"- {rec}")
            pdf.ln(5)
            
        # Footer
        pdf.set_y(-15)
        pdf.set_font("Arial", "I", 8)
        pdf.cell(0, 10, "Confidential - Pharma Market Intelligence Agent Internal Report", align="C")
        
        pdf_path = os.path.join(self.briefs_dir, "latest_brief.pdf")
        pdf.output(pdf_path)
        print(f"PDF Strategy Report Generated: {pdf_path}")

brief_generator = BriefGenerator()
