"""
Alert manager - sends notifications when high-severity anomalies are detected.
Currently supports Slack webhooks.
"""
import json
import os
import requests
from typing import Optional
from dotenv import load_dotenv

from models import Event, AnomalyScore

load_dotenv()

SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")


class AlertManager:
    """Manages sending alerts for suspicious events"""
    
    def __init__(self):
        self.slack_webhook = SLACK_WEBHOOK_URL
    
    def send_slack_alert(self, event: Event, anomaly: AnomalyScore):
        """
        Send a Slack alert for a high-severity anomaly.
        
        Args:
            event: The suspicious event
            anomaly: The anomaly score record
        """
        if not self.slack_webhook:
            print("⚠️  Slack webhook not configured. Skipping alert.")
            return
        
        # Parse reasons
        try:
            reasons = json.loads(anomaly.reasons) if anomaly.reasons else []
        except:
            reasons = [anomaly.reasons] if anomaly.reasons else []
        
        # Format the alert message
        message = {
            "text": "🚨 HIGH SEVERITY ANOMALY DETECTED",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "🚨 High Severity Anomaly Detected"
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Event ID:*\n{event.id}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*User ID:*\n{event.user_id}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Anomaly Score:*\n{anomaly.score:.3f}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Severity:*\n{anomaly.severity.value}"
                        }
                    ]
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Amount:*\n${event.amount:.2f}" if event.amount else "*Amount:*\nN/A"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Merchant:*\n{event.merchant or 'N/A'}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Location:*\n{event.location or 'N/A'}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Timestamp:*\n{event.timestamp}"
                        }
                    ]
                }
            ]
        }
        
        # Add reasons if available
        if reasons:
            reasons_text = ", ".join(reasons)
            message["blocks"].append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Reasons:*\n{reasons_text}"
                }
            })
        
        try:
            response = requests.post(
                self.slack_webhook,
                json=message,
                headers={"Content-Type": "application/json"},
                timeout=5
            )
            response.raise_for_status()
            print(f"✅ Slack alert sent for event {event.id}")
        except Exception as e:
            print(f"❌ Error sending Slack alert: {e}")
    
    def send_alert(self, event: Event, anomaly: AnomalyScore):
        """
        Send alert for an anomaly (currently only Slack).
        Can be extended to support email, SMS, etc.
        """
        if anomaly.severity.value == "HIGH":
            self.send_slack_alert(event, anomaly)
        else:
            print(f"ℹ️  Anomaly {anomaly.id} is {anomaly.severity.value} - no alert sent")

