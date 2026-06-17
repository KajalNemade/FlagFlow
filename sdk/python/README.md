# FlagFlow Python SDK

```bash
pip install flagflow-sdk
```

## Quick start

```python
from flagflow import FlagFlowClient, UserContext

client = FlagFlowClient(
    api_url="http://localhost:8000",
    workspace_slug="flagflow-demo",
    environment="production",
)

user = UserContext(user_key="user-123", plan="pro")

if client.is_enabled("new_checkout_flow", user):
    show_new_checkout()

variant = client.get_variant("price_test", user, default="control")

client.track("purchase", user, {"revenue": 49.99})

client.close()
```
