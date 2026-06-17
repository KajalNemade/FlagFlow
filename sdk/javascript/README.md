# @flagflow/sdk

```bash
npm install @flagflow/sdk
```

```typescript
import { FlagFlowClient } from '@flagflow/sdk';

const client = new FlagFlowClient({
  apiUrl: 'http://localhost:8000',
  workspaceSlug: 'flagflow-demo',
  environment: 'production',
});

const enabled = await client.isEnabled('new_checkout_flow', { userKey: 'user-123', plan: 'pro' });
const variant = await client.getVariant('price_test', { userKey: 'user-123' }, 'control');

client.close();
```
