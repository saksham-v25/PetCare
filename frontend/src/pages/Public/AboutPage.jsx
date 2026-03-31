const AboutPage = () => (
  <section className="mx-auto w-full max-w-4xl px-4 py-14 sm:px-6">
    <h1 className="text-3xl font-extrabold text-slate-900">About PetCare AI</h1>
    <p className="mt-4 leading-relaxed text-slate-600">
      PetCare AI is a smart adoption and veterinary support platform designed to improve outcomes for pets,
      adopters, shelters, and veterinarians. We combine responsible workflows with accessible AI assistance.
    </p>
    <div className="mt-8 grid gap-4 sm:grid-cols-2">
      <article className="rounded-2xl border border-slate-200 bg-white p-5">
        <h2 className="font-bold text-slate-900">Our Mission</h2>
        <p className="mt-2 text-sm text-slate-600">Make pet adoption safer, more transparent, and easier for first-time owners.</p>
      </article>
      <article className="rounded-2xl border border-slate-200 bg-white p-5">
        <h2 className="font-bold text-slate-900">Our Focus</h2>
        <p className="mt-2 text-sm text-slate-600">Verified listings, smart matching, accessible vet care, and accountable handover flow.</p>
      </article>
    </div>
  </section>
);

export default AboutPage;

