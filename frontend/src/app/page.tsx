import Link from "next/link";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white">
      {/* Nav */}
      <nav className="border-b border-[var(--border)] h-14 flex items-center justify-between px-6 sticky top-0 bg-white z-10">
        <div className="flex items-center gap-2 font-semibold text-[15px]">
          <div className="w-7 h-7 bg-[var(--purple)] rounded-lg flex items-center justify-center text-white text-[12px] font-bold">FF</div>
          FlagFlow
        </div>
        <div className="flex gap-2">
          <Link href="/auth/login" className="px-3 py-1.5 text-[13px] text-[var(--text2)] hover:text-[var(--text)]">Sign in</Link>
          <Link href="/auth/signup" className="px-3.5 py-1.5 bg-[var(--purple)] text-white text-[13px] font-medium rounded-lg hover:bg-[var(--purple2)]">Get started</Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="text-center px-6 py-20 max-w-3xl mx-auto">
        <div className="inline-flex items-center gap-2 bg-[var(--purple3)] text-[var(--purple)] px-3 py-1 rounded-full text-[12px] font-semibold mb-6">
          🚀 Open-source · Free forever
        </div>
        <h1 className="text-[44px] font-bold leading-tight text-[var(--text)] mb-4">
          Ship faster with<br/><span className="text-[var(--purple)]">feature flags</span>
        </h1>
        <p className="text-[17px] text-[var(--text2)] mb-8">
          Deploy with confidence. Toggle features instantly, run A/B tests, and roll out to 1% of users — without redeploying.
        </p>
        <div className="flex gap-3 justify-center">
          <Link href="/auth/signup" className="px-6 py-3 bg-[var(--purple)] text-white text-[14px] font-medium rounded-xl hover:bg-[var(--purple2)] transition-colors">
            Get started free →
          </Link>
          <Link href="/dashboard" className="px-6 py-3 border border-[var(--border)] text-[var(--text)] text-[14px] font-medium rounded-xl hover:bg-[var(--bg3)] transition-colors">
            View demo
          </Link>
        </div>
      </section>

      {/* Features */}
      <section className="px-6 py-16 bg-[var(--bg3)]">
        <div className="max-w-4xl mx-auto grid grid-cols-1 md:grid-cols-3 gap-5">
          {[
            { icon: "⚡", title: "Instant updates", desc: "Change any flag and it propagates to all SDKs in under 100ms." },
            { icon: "📊", title: "Percentage rollouts", desc: "Roll out to 1%, 10%, 50% of users with consistent hashing." },
            { icon: "🧪", title: "A/B testing", desc: "Run experiments with real statistical significance tracking." },
            { icon: "🎯", title: "User targeting", desc: "Target by email, plan, country, or any custom attribute." },
            { icon: "🔴", title: "Kill switch", desc: "One click to disable any feature instantly in production." },
            { icon: "📈", title: "Analytics", desc: "See evaluations, unique users, and latency in real time." },
          ].map((f) => (
            <div key={f.title} className="bg-white border border-[var(--border)] rounded-xl p-5">
              <div className="text-2xl mb-3">{f.icon}</div>
              <div className="font-semibold mb-1.5">{f.title}</div>
              <div className="text-[13px] text-[var(--text2)] leading-relaxed">{f.desc}</div>
            </div>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="text-center px-6 py-16">
        <h2 className="text-[28px] font-bold mb-4">Start shipping safer today</h2>
        <Link href="/auth/signup" className="inline-block px-8 py-3 bg-[var(--purple)] text-white text-[15px] font-medium rounded-xl hover:bg-[var(--purple2)] transition-colors">
          Create free account
        </Link>
        <p className="text-[13px] text-[var(--text3)] mt-3">Demo login: demo@flagflow.dev / flagflow123</p>
      </section>
    </div>
  );
}
