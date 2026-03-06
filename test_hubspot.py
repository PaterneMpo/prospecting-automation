from dotenv import load_dotenv
from crm.hubspot_client import HubSpotClient

load_dotenv()

client = HubSpotClient()
contact = client.upsert_contact(
    email="test.demo@example.com",
    first_name="Test",
    last_name="Demo",
    job_title="Sales Director",
    company="Acme Corp",
)
print(f"✅ Contact créé : id={contact.id}")