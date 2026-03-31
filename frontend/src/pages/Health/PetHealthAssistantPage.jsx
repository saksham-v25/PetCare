import { useState } from "react";
import axios from "axios";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const symptomTags = ["Vomiting", "Diarrhea", "Lethargy", "Loss of appetite", "Coughing", "Fever"];

const PetHealthAssistantPage = ({ API }) => {
  const [petType, setPetType] = useState("dog");
  const [symptoms, setSymptoms] = useState("");
  const [urgency, setUrgency] = useState("normal");
  const [result, setResult] = useState("");
  const [guidance, setGuidance] = useState(null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    try {
      setLoading(true);
      const res = await axios.post(`${API}/ai/predict-disease`, {
        pet_type: petType,
        symptoms,
        pet_age: 2,
        breed: "",
        severity_level: urgency,
        duration_hours: null,
        appetite_change: "",
        energy_level: "",
        additional_notes: "",
      });
      setGuidance(res?.data || null);
      setResult(res?.data?.summary || res?.data?.prediction || "No guidance returned.");
    } catch {
      setGuidance(null);
      setResult("Could not fetch AI guidance right now.");
    } finally {
      setLoading(false);
    }
  };

  const addTag = (tag) => setSymptoms((prev) => (prev ? `${prev}, ${tag}` : tag));

  return (
    <section className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
      <h1 className="text-3xl font-extrabold text-slate-900">AI Symptom Guidance</h1>
      <p className="mt-2 text-slate-600">Preliminary care suggestions to help you decide next steps.</p>

      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
          <Select value={petType} onValueChange={setPetType}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="dog">Dog</SelectItem>
              <SelectItem value="cat">Cat</SelectItem>
              <SelectItem value="other">Other</SelectItem>
            </SelectContent>
          </Select>

          <Select value={urgency} onValueChange={setUrgency}>
            <SelectTrigger><SelectValue placeholder="Urgency" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="normal">Normal</SelectItem>
              <SelectItem value="urgent">Urgent</SelectItem>
              <SelectItem value="critical">Critical</SelectItem>
            </SelectContent>
          </Select>

          <Textarea value={symptoms} onChange={(e) => setSymptoms(e.target.value)} placeholder="Describe symptoms, timeline, appetite, energy level..." className="min-h-36" />

          <div className="flex flex-wrap gap-2">
            {symptomTags.map((tag) => (
              <button key={tag} type="button" onClick={() => addTag(tag)} className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200">#{tag.replace(/\s+/g, "")}</button>
            ))}
          </div>

          <Button onClick={run} disabled={loading || !symptoms.trim()} className="rounded-xl bg-sky-600 text-white hover:bg-sky-700">
            {loading ? "Analyzing..." : "Get AI Guidance"}
          </Button>
        </div>

        <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
          <p className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs font-medium text-amber-800">
            This tool provides general pet care guidance only and is not a medical diagnosis. Please consult a licensed veterinarian for proper treatment.
          </p>
          {urgency === "critical" && (
            <p className="rounded-xl border border-red-200 bg-red-50 p-3 text-xs font-semibold text-red-700">
              Emergency guidance: If your pet has breathing issues, seizure, collapse, or continuous vomiting, contact the nearest emergency vet immediately.
            </p>
          )}
          <div className="min-h-52 rounded-xl bg-slate-50 p-4 text-sm leading-relaxed text-slate-700">
            {result || "AI response will appear here after analysis."}
          </div>
          {guidance && (
            <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-700">
              <div>
                <p className="font-semibold text-slate-900">Summary</p>
                <p>{guidance.summary || "General pet care guidance based on the symptoms provided."}</p>
              </div>
              <div>
                <p className="font-semibold text-slate-900">Urgency</p>
                <p>{guidance.urgency_level} ({guidance.urgency_score}/100)</p>
              </div>
              <div>
                <p className="font-semibold text-slate-900">Possible concerns</p>
                <ul className="list-disc pl-5">
                  {(guidance.possible_concerns || []).map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
              <div>
                <p className="font-semibold text-slate-900">Immediate actions</p>
                <ul className="list-disc pl-5">
                  {(guidance.immediate_actions || []).map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
              <div>
                <p className="font-semibold text-slate-900">When to visit a vet</p>
                <p>{guidance.when_to_visit_vet}</p>
              </div>
              <p className="text-xs text-slate-500">{guidance.disclaimer}</p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
};

export default PetHealthAssistantPage;

