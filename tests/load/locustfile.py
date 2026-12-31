"""Locust load test for TrustVault public verification and quote endpoints."""

from locust import HttpUser, between, task


class TrustVaultUser(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(2)
    def health(self):
        self.client.get("/health")

    @task(3)
    def remittance_quote(self):
        self.client.get("/api/v1/transfers/quote?corridor=AED-INR&amount_source=500")

    @task(2)
    def public_verify(self):
        self.client.get("/api/v1/verify/0x" + "0" * 64)

    @task(1)
    def scam_alerts(self):
        self.client.get("/api/v1/community/scam-alerts")
