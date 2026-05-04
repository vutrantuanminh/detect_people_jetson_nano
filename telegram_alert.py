# telegram_alert.py — Telegram Bot Alert Module
import requests
import cv2
import tempfile
import os


class TelegramAlert:
    """Send alerts via Telegram Bot when people count exceeds threshold."""

    def __init__(self, bot_token, chat_id, threshold=10):
        """
        Args:
            bot_token: Telegram Bot API token
            chat_id: Target chat ID
            threshold: Alert when current_inside exceeds this value
        """
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.threshold = threshold
        self.api_url = "https://api.telegram.org/bot{}/".format(bot_token)
        self._alert_sent = False  # Avoid spamming

    @property
    def is_configured(self):
        """Check if Telegram credentials are set."""
        return bool(self.bot_token) and bool(self.chat_id)

    def check_and_alert(self, current_inside, frame=None):
        """
        Check threshold and send alert if needed.

        Args:
            current_inside: Current number of people inside
            frame: Optional frame to send as snapshot
        """
        if not self.is_configured:
            return

        if current_inside > self.threshold and not self._alert_sent:
            msg = "⚠️ ALERT: {} people detected inside! (Threshold: {})".format(
                current_inside, self.threshold)
            self.send_message(msg)

            if frame is not None:
                self.send_photo(frame, caption=msg)

            self._alert_sent = True
            print("[Telegram] Alert sent: {}".format(msg))

        elif current_inside <= self.threshold:
            self._alert_sent = False  # Reset for next alert

    def send_message(self, text):
        """Send a text message via Telegram."""
        try:
            url = self.api_url + "sendMessage"
            data = {"chat_id": self.chat_id, "text": text}
            requests.post(url, data=data, timeout=5)
        except Exception as e:
            print("[Telegram] Error sending message: {}".format(e))

    def send_photo(self, frame, caption=""):
        """Send a photo (OpenCV frame) via Telegram."""
        try:
            # Save frame to temp file
            tmp_path = "/tmp/alert_snapshot.jpg"
            cv2.imwrite(tmp_path, frame)

            url = self.api_url + "sendPhoto"
            data = {"chat_id": self.chat_id, "caption": caption}
            with open(tmp_path, "rb") as photo:
                files = {"photo": photo}
                requests.post(url, data=data, files=files, timeout=10)

            os.remove(tmp_path)
        except Exception as e:
            print("[Telegram] Error sending photo: {}".format(e))
