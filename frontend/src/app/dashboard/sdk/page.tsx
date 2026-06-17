"use client";
import { useState } from "react";
import { PageHeader, Tabs, Card } from "@/components/ui";

const TABS = [
  { id: "python", label: "Python" },
  { id: "js",     label: "JavaScript" },
  { id: "react",  label: "React" },
  { id: "api",    label: "REST API" },
];

function Code({ children }: { children: React.ReactNode }) {
  return <div className="code-block">{children}</div>;
}
const kw  = (s: string) => <span className="code-kw">{s}</span>;
const str = (s: string) => <span className="code-str">{s}</span>;
const fn  = (s: string) => <span className="code-fn">{s}</span>;
const cm  = (s: string) => <span className="code-cm">{s}</span>;

export default function SDKPage() {
  const [tab, setTab] = useState("python");

  return (
    <>
      <PageHeader title="SDK setup" subtitle="Integrate feature flags in your application in under 5 minutes" />
      <Tabs tabs={TABS} active={tab} onChange={setTab} />

      {tab === "python" && (
        <div className="space-y-4">
          <Card><div className="font-medium mb-2">1. Install</div><Code>pip install flagflow-sdk</Code></Card>
          <Card><div className="font-medium mb-2">2. Initialize</div>
            <Code>{kw("from")} flagflow {kw("import")} FlagFlowClient, UserContext<br/><br/>
              client = {fn("FlagFlowClient")}(<br/>
              &nbsp;&nbsp;sdk_key={str('"ff_prod_your_key_here"')},<br/>
              &nbsp;&nbsp;environment={str('"production"')},<br/>
              )
            </Code>
          </Card>
          <Card><div className="font-medium mb-2">3. Evaluate a flag</div>
            <Code>user = {fn("UserContext")}(user_key={str('"user-123"')}, plan={str('"pro"')})<br/><br/>
              {kw("if")} client.{fn("is_enabled")}({str('"new_checkout_flow"')}, user):<br/>
              &nbsp;&nbsp;{cm("# Show new checkout")}<br/>
              &nbsp;&nbsp;{kw("return")} {fn("render_new_checkout")}()
            </Code>
          </Card>
          <Card><div className="font-medium mb-2">4. Percentage rollout</div>
            <Code>{cm("# Consistent hashing — same user always gets same result")}<br/>
              {cm("# bucket = mmh3(flag_key + user_key) % 10000")}<br/>
              {cm("# user in rollout if bucket &lt; rollout_pct * 100")}<br/><br/>
              {cm("# The evaluation engine handles this automatically")}<br/>
              enabled = client.{fn("is_enabled")}({str('"payment_v3"')}, user)
            </Code>
          </Card>
        </div>
      )}

      {tab === "js" && (
        <div className="space-y-4">
          <Card><div className="font-medium mb-2">1. Install</div><Code>npm install @flagflow/sdk</Code></Card>
          <Card><div className="font-medium mb-2">2. Initialize</div>
            <Code>{kw("import")} {"{ FlagFlow }"} {kw("from")} {str("'@flagflow/sdk'")}<br/><br/>
              {kw("const")} client = {kw("new")} {fn("FlagFlow")}({"{"}<br/>
              &nbsp;&nbsp;sdkKey: {str('"ff_prod_your_key_here"')},<br/>
              &nbsp;&nbsp;environment: {str('"production"')},<br/>
              {"}"})
            </Code>
          </Card>
          <Card><div className="font-medium mb-2">3. Evaluate</div>
            <Code>{kw("const")} enabled = {kw("await")} client.{fn("isEnabled")}({str('"new_checkout_flow"')}, {"{"}<br/>
              &nbsp;&nbsp;userKey: {str('"user-123"')},<br/>
              &nbsp;&nbsp;plan: {str('"pro"')},<br/>
              {"}"})
            </Code>
          </Card>
        </div>
      )}

      {tab === "react" && (
        <div className="space-y-4">
          <Card><div className="font-medium mb-2">1. Wrap your app</div>
            <Code>{kw("import")} {"{ FlagFlowProvider }"} {kw("from")} {str("'@flagflow/react'")}<br/><br/>
              {kw("export default function")} {fn("App")}() {"{"}<br/>
              &nbsp;&nbsp;{kw("return")} (<br/>
              &nbsp;&nbsp;&nbsp;&nbsp;&lt;{fn("FlagFlowProvider")} sdkKey={str('"ff_prod_..."')} environment={str('"production"')}{">"}<br/>
              &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&lt;YourApp /{">"}<br/>
              &nbsp;&nbsp;&nbsp;&nbsp;&lt;/{fn("FlagFlowProvider")}{">"}<br/>
              &nbsp;&nbsp;)<br/>
              {"}"}
            </Code>
          </Card>
          <Card><div className="font-medium mb-2">2. Use the hook</div>
            <Code>{kw("import")} {"{ useFlag }"} {kw("from")} {str("'@flagflow/react'")}<br/><br/>
              {kw("function")} {fn("Checkout")}() {"{"}<br/>
              &nbsp;&nbsp;{kw("const")} enabled = {fn("useFlag")}({str('"new_checkout_flow"')})<br/>
              &nbsp;&nbsp;{kw("return")} enabled ? &lt;{fn("NewCheckout")} /{">"} : &lt;{fn("OldCheckout")} /{">"}<br/>
              {"}"}
            </Code>
          </Card>
        </div>
      )}

      {tab === "api" && (
        <div className="space-y-4">
          <Card>
            <div className="font-medium mb-2">POST /api/v1/evaluate</div>
            <Code>curl -X POST http://localhost:8000/api/v1/evaluate \<br/>
              &nbsp;&nbsp;-H {str('"Content-Type: application/json"')} \<br/>
              &nbsp;&nbsp;-d {"'{"}<br/>
              &nbsp;&nbsp;&nbsp;&nbsp;{str('"flag_key"')}: {str('"new_checkout_flow"')},<br/>
              &nbsp;&nbsp;&nbsp;&nbsp;{str('"environment"')}: {str('"production"')},<br/>
              &nbsp;&nbsp;&nbsp;&nbsp;{str('"context"')}: {"{"}{str('"user_key"')}: {str('"user-123"')}, {str('"plan"')}: {str('"pro"')}{"}"}<br/>
              &nbsp;&nbsp;{"}'"}
            </Code>
            <div className="font-medium mt-3 mb-2">Response</div>
            <Code>{"{"}<br/>
              &nbsp;&nbsp;{str('"flag_key"')}: {str('"new_checkout_flow"')},<br/>
              &nbsp;&nbsp;{str('"value"')}: {kw("true")},<br/>
              &nbsp;&nbsp;{str('"reason"')}: {str('"ROLLOUT"')},<br/>
              &nbsp;&nbsp;{str('"enabled"')}: {kw("true")}<br/>
              {"}"}
            </Code>
          </Card>
        </div>
      )}
    </>
  );
}
