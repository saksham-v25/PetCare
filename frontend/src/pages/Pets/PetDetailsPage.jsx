import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";
import { addNotification } from "@/lib/localState";

const PetDetailsPage = ({ API }) => {
  const { petId } = useParams();
  const { user } = useAuth();
  const [pet, setPet] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const run = async () => {
      try {
        setLoading(true);
        const res = await axios.get(`${API}/pets/${petId}`);
        setPet(res.data);
      } catch {
        toast.error("Pet details could not be loaded");
      } finally {
        setLoading(false);
      }
    };
    run();
  }, [API, petId]);

  const apply = async () => {
    if (!user || user.role !== "adopter") {
      toast.error("Login as adopter to apply");
      return;
    }
    try {
      setSubmitting(true);
      await axios.post(`${API}/adoption-requests`, { pet_id: petId, message: "Interested in adoption" });
      addNotification(`Adoption request submitted for ${pet?.name || "pet"}`, "success");
      toast.success("Adoption request submitted");
    } catch (error) {
      toast.error(error?.response?.data?.detail || "Failed to apply");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <section className="mx-auto max-w-7xl px-4 py-10 sm:px-6"><div className="h-80 animate-pulse rounded-2xl bg-slate-200" /></section>;
  if (!pet) return <section className="mx-auto max-w-7xl px-4 py-10 sm:px-6"><div className="rounded-2xl border bg-white p-6">Pet not found.</div></section>;

  const statusClass = pet.adoption_status === "adopted"
    ? "bg-slate-200 text-slate-700"
    : pet.adoption_status === "pending"
    ? "bg-amber-100 text-amber-700"
    : "bg-emerald-100 text-emerald-700";

  return (
    <section className="mx-auto grid w-full max-w-7xl gap-8 px-4 py-10 sm:px-6 lg:grid-cols-2">
      <img src={pet.image || "https://images.unsplash.com/photo-1548767797-d8c844163c4c?auto=format&fit=crop&w=1200&q=80"} alt={pet.name} className="h-[420px] w-full rounded-3xl object-cover" />
      <div className="space-y-5">
        <div className="flex items-center gap-2">
          <h1 className="text-3xl font-extrabold text-slate-900">{pet.name}</h1>
          <span className={`rounded-full px-3 py-1 text-xs font-bold uppercase ${statusClass}`}>{pet.adoption_status}</span>
        </div>
        <p className="text-slate-600">{pet.breed} • {pet.age} years • {pet.gender}</p>
        <p className="rounded-xl bg-sky-50 p-4 text-sm text-sky-900">
          <strong>AI Bio:</strong> {pet.ai_bio || `${pet.name} is affectionate, adaptable, and great for families seeking a gentle companion.`}
        </p>
        <p className="text-sm leading-relaxed text-slate-600">{pet.description || "Health checked and ready for a loving forever home."}</p>

        <div className="rounded-2xl border border-slate-200 bg-white p-4">
          <p className="text-sm font-semibold text-slate-900">Health & Vaccination</p>
          <p className="mt-1 text-sm text-slate-600">Health: {pet.health_status || "Vaccinated and stable"}</p>
          <p className="text-sm text-slate-600">Vaccination Records: Available in digital passport after approval.</p>
        </div>

        <div className="flex gap-2">
          <Button onClick={apply} disabled={submitting || pet.adoption_status !== "available"} className="rounded-xl bg-orange-500 text-white hover:bg-orange-600">
            {submitting ? "Processing..." : "Apply for Adoption"}
          </Button>
          <Button variant="outline" className="rounded-xl border-sky-300 text-sky-700">Share Profile</Button>
        </div>
      </div>
    </section>
  );
};

export default PetDetailsPage;

