import { Link } from "react-router-dom";
import { CheckCircle2, ShieldCheck, Sparkles, Stethoscope } from "lucide-react";
import { Button } from "@/components/ui/button";

const featureCards = [
  {
    title: "Verified Adoption Flow",
    description: "Shelter verification, transparent status tracking, and secure handover workflows.",
  },
  {
    title: "AI Smart Matching",
    description: "Recommendation engine plus preference quiz to match pet lifestyle compatibility.",
  },
  {
    title: "Vet Care Network",
    description: "Find nearby veterinarians, book appointments, and manage records digitally.",
  },
];

const HomePage = () => {
  return (
    <div>
      <section className="relative overflow-hidden border-b border-slate-200 bg-gradient-to-br from-sky-50 via-white to-orange-50">
        <div className="mx-auto grid w-full max-w-7xl gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:py-20">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full border border-sky-200 bg-white px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] text-sky-700">
              <Sparkles className="h-3.5 w-3.5" /> Trusted Pet Platform
            </p>
            <h1 className="mt-5 text-4xl font-extrabold leading-tight text-slate-900 sm:text-5xl">
              Smart Adoption and Veterinary Care, built for real families.
            </h1>
            <p className="mt-5 max-w-xl text-lg text-slate-600">
              Discover pets, run AI compatibility checks, consult veterinarians, and manage your full adoption journey with confidence.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/pets"><Button className="rounded-xl bg-orange-500 px-6 text-white hover:bg-orange-600">Browse Pets</Button></Link>
              <Link to="/match"><Button variant="outline" className="rounded-xl border-sky-300 text-sky-700">Find My Ideal Pet</Button></Link>
            </div>
            <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-2xl font-bold text-slate-900">3-Step</p>
                <p className="text-sm text-slate-600">Adoption process with live status updates</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-2xl font-bold text-slate-900">AI + Vet</p>
                <p className="text-sm text-slate-600">Smart guidance backed by clinical workflows</p>
              </div>
            </div>
          </div>

          <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <img
              src="https://images.unsplash.com/photo-1548199973-03cce0bbc87b?auto=format&fit=crop&w=1200&q=80"
              alt="Golden retriever smiling"
              className="h-72 w-full rounded-2xl object-cover"
            />
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <div className="rounded-xl bg-sky-50 p-3 text-sm text-sky-800">
                <p className="font-semibold">AI Matching</p>
                <p>Compatibility insights for your lifestyle</p>
              </div>
              <div className="rounded-xl bg-orange-50 p-3 text-sm text-orange-800">
                <p className="font-semibold">Secure Adoption</p>
                <p>Mock payment + transparent handover records</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl px-4 py-14 sm:px-6">
        <div className="mb-8 flex items-center justify-between">
          <h2 className="text-2xl font-bold text-slate-900">How it works</h2>
          <Link to="/about" className="text-sm font-semibold text-sky-700 hover:text-sky-800">Learn more</Link>
        </div>
        <div className="grid gap-5 md:grid-cols-3">
          {featureCards.map((feature) => (
            <article key={feature.title} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h3 className="text-lg font-bold text-slate-900">{feature.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{feature.description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="mx-auto grid w-full max-w-7xl gap-5 px-4 pb-14 sm:grid-cols-3 sm:px-6">
        <article className="rounded-2xl border border-slate-200 bg-white p-6">
          <ShieldCheck className="h-5 w-5 text-sky-600" />
          <h3 className="mt-3 font-bold text-slate-900">Trust & Verification</h3>
          <p className="mt-2 text-sm text-slate-600">Role-based verification and admin moderation to keep adoptions safe.</p>
        </article>
        <article className="rounded-2xl border border-slate-200 bg-white p-6">
          <Stethoscope className="h-5 w-5 text-orange-500" />
          <h3 className="mt-3 font-bold text-slate-900">AI Pet Health Assistant</h3>
          <p className="mt-2 text-sm text-slate-600">Preliminary care guidance with clear veterinary safety warnings.</p>
        </article>
        <article className="rounded-2xl border border-slate-200 bg-white p-6">
          <CheckCircle2 className="h-5 w-5 text-emerald-600" />
          <h3 className="mt-3 font-bold text-slate-900">Transparent Status</h3>
          <p className="mt-2 text-sm text-slate-600">Pending, approved, rejected, and delivered states across full adoption lifecycle.</p>
        </article>
      </section>
    </div>
  );
};

export default HomePage;

