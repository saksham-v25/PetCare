import { useMemo, useState } from "react";
import axios from "axios";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";

const questions = [
  { key: "home", label: "Home type", options: ["Apartment", "House"] },
  { key: "energy", label: "Preferred pet energy", options: ["Calm", "Moderate", "Active"] },
  { key: "experience", label: "Owner experience", options: ["First-time", "Intermediate", "Experienced"] },
  { key: "kids", label: "Kids in family", options: ["Yes", "No"] },
  { key: "otherPets", label: "Other pets at home", options: ["Yes", "No"] },
  { key: "budget", label: "Monthly budget", options: ["Low", "Medium", "High"] },
  { key: "size", label: "Preferred size", options: ["Small", "Medium", "Large"] },
  { key: "age", label: "Preferred pet age", options: ["Puppy/Kitten", "Young", "Adult"] },
  { key: "species", label: "Species preference", options: ["Dog", "Cat", "Any"] },
  { key: "grooming", label: "Grooming tolerance", options: ["Low", "Medium", "High"] },
  { key: "time", label: "Time available daily", options: ["< 1 hr", "1-3 hrs", "> 3 hrs"] },
];

const MatchingQuizPage = ({ API }) => {
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState({});
  const [pets, setPets] = useState([]);
  const [recommendationResult, setRecommendationResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [completed, setCompleted] = useState(false);

  const current = questions[step];
  const progress = Math.round(((step + 1) / questions.length) * 100);

  const buildRecommendationPayload = (nextAnswers) => ({
    home_type: nextAnswers.home,
    activity_level: nextAnswers.energy,
    experience_level: nextAnswers.experience,
    has_kids: nextAnswers.kids === "Yes",
    has_other_pets: nextAnswers.otherPets === "Yes",
    budget_range: String(nextAnswers.budget || "").toLowerCase(),
    preferred_size: String(nextAnswers.size || "").toLowerCase(),
    preferred_age: String(nextAnswers.age || "").toLowerCase(),
    preferred_species: String(nextAnswers.species || "").toLowerCase(),
    grooming_tolerance: String(nextAnswers.grooming || "").toLowerCase(),
    time_available_daily: nextAnswers.time,
    notes: "Quiz completion flow",
  });

  const saveAnswer = async (value) => {
    const next = { ...answers, [current.key]: value };
    setAnswers(next);

    if (step === questions.length - 1) {
      setLoading(true);
      try {
        const res = await axios.post(`${API}/ai/smart-match`, buildRecommendationPayload(next));
        setRecommendationResult(res.data || null);
        setPets([]);
        setCompleted(true);
      } catch {
        try {
          const res = await axios.get(`${API}/pets`, { params: { status: "available" } });
          setPets(res.data || []);
          setRecommendationResult(null);
          setCompleted(true);
        } catch {
          setPets([]);
          setRecommendationResult(null);
          setCompleted(true);
        }
      } finally {
        setLoading(false);
      }
      return;
    }
    setStep((s) => s + 1);
  };

  const scored = useMemo(() => {
    const preferredSpecies = answers.species;
    return [...pets]
      .map((pet) => {
        let score = 70;
        if (preferredSpecies === "Any") score += 8;
        if (preferredSpecies === "Dog" && /dog|retriever|beagle|poodle|husky|shepherd/i.test(pet.breed || "")) score += 12;
        if (preferredSpecies === "Cat" && /cat|siamese|persian/i.test(pet.breed || "")) score += 12;
        if (answers.energy === "Calm" && /calm|gentle|quiet/i.test(pet.description || "")) score += 10;
        if (answers.kids === "Yes" && /friendly|family|playful/i.test(pet.description || "")) score += 8;
        return { ...pet, score: Math.min(99, score) };
      })
      .sort((a, b) => b.score - a.score)
      .slice(0, 6);
  }, [answers, pets]);

  const backendMatches = recommendationResult?.matches || [];
  const recommendationHighlights = recommendationResult?.highlights || [];

  return (
    <section className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
      <h1 className="text-3xl font-extrabold text-slate-900">Find My Ideal Pet</h1>
      <p className="mt-2 text-slate-600">Complete the quiz for compatibility-based recommendations.</p>

      {!completed ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-6">
          <div className="mb-4 flex items-center justify-between text-sm font-semibold text-slate-600">
            <span>Question {step + 1} of {questions.length}</span>
            <span>{progress}%</span>
          </div>
          <div className="h-2 rounded-full bg-slate-200">
            <div className="h-2 rounded-full bg-sky-600" style={{ width: `${progress}%` }} />
          </div>
          <h2 className="mt-6 text-xl font-bold text-slate-900">{current.label}</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {current.options.map((option) => (
              <button key={option} onClick={() => saveAnswer(option)} className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-left font-medium text-slate-700 transition hover:border-sky-300 hover:bg-sky-50 hover:text-sky-800">
                {option}
              </button>
            ))}
          </div>
          {step > 0 && <Button variant="outline" className="mt-5 rounded-xl" onClick={() => setStep((s) => s - 1)}>Back</Button>}
        </div>
      ) : loading ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-8 text-center">Generating recommendations...</div>
      ) : backendMatches.length > 0 ? (
        <div className="mt-8 space-y-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <h2 className="text-xl font-bold text-slate-900">Explainable Matches</h2>
            <p className="mt-2 text-sm text-slate-600">{recommendationResult?.explanation || "These pets were ranked using your lifestyle preferences."}</p>
            {Array.isArray(recommendationHighlights) && recommendationHighlights.length > 0 && (
              <div className="mt-4 flex flex-wrap gap-2">
                {recommendationHighlights.filter(Boolean).map((item) => (
                  <span key={item} className="rounded-full bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-700">
                    {item}
                  </span>
                ))}
              </div>
            )}
          </div>
          {backendMatches.map((match) => (
            <article key={match.pet?.id} className="rounded-2xl border border-slate-200 bg-white p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="text-lg font-bold text-slate-900">{match.pet?.name}</h3>
                  <p className="text-sm text-slate-600">{match.pet?.breed} • {match.pet?.age} years • {match.pet?.gender}</p>
                  <p className="mt-1 text-xs font-semibold uppercase tracking-wide text-slate-500">Rank #{match.rank || 1}</p>
                  <p className="mt-1 text-sm text-slate-500">{(match.reasons || []).slice(0, 3).join(" • ")}</p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {(match.compatibility_breakdown || []).slice(0, 3).map((item) => (
                      <span key={`${match.pet?.id}-${item.label}`} className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
                        {item.label}: {item.score}%
                      </span>
                    ))}
                  </div>
                  {Array.isArray(match.cautions) && match.cautions.length > 0 && (
                    <p className="mt-2 text-xs text-amber-700">Note: {match.cautions[0]}</p>
                  )}
                </div>
                <span className="rounded-full bg-orange-100 px-3 py-1 text-xs font-bold text-orange-700">{match.score}% Compatibility</span>
              </div>
              <div className="mt-3">
                <Link to={`/pets/${match.pet?.id}`}>
                  <Button className="rounded-xl bg-sky-600 text-white hover:bg-sky-700">View Pet</Button>
                </Link>
              </div>
            </article>
          ))}
          <div className="pt-2">
            <Button
              variant="outline"
              className="rounded-xl"
              onClick={() => {
                setCompleted(false);
                setStep(0);
                setAnswers({});
                setPets([]);
                setRecommendationResult(null);
              }}
            >
              Retake Quiz
            </Button>
          </div>
        </div>
      ) : scored.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center text-slate-600">
          No compatible pets found right now. Try broadening preferences.
          <div className="mt-4">
            <Button variant="outline" className="rounded-xl" onClick={() => { setCompleted(false); setStep(0); setAnswers({}); setPets([]); setRecommendationResult(null); }}>
              Retake Quiz
            </Button>
          </div>
        </div>
      ) : (
        <div className="mt-8 space-y-4">
          {scored.map((pet) => (
            <article key={pet.id} className="rounded-2xl border border-slate-200 bg-white p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="text-lg font-bold text-slate-900">{pet.name}</h3>
                  <p className="text-sm text-slate-600">{pet.breed} • {pet.age} years • {pet.gender}</p>
                  <p className="mt-1 text-sm text-slate-500">Why match: fits your {answers.home?.toLowerCase() || "home"} and {answers.energy?.toLowerCase() || "energy"} preference.</p>
                </div>
                <span className="rounded-full bg-orange-100 px-3 py-1 text-xs font-bold text-orange-700">{pet.score}% Compatibility</span>
              </div>
              <div className="mt-3">
                <Link to={`/pets/${pet.id}`}>
                  <Button className="rounded-xl bg-sky-600 text-white hover:bg-sky-700">View Pet</Button>
                </Link>
              </div>
            </article>
          ))}
          <div className="pt-2">
            <Button
              variant="outline"
              className="rounded-xl"
              onClick={() => {
                setCompleted(false);
                setStep(0);
                setAnswers({});
                setPets([]);
                setRecommendationResult(null);
              }}
            >
              Retake Quiz
            </Button>
          </div>
        </div>
      )}
    </section>
  );
};

export default MatchingQuizPage;

