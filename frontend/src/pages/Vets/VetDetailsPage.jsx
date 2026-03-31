import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/context/AuthContext";

const VetDetailsPage = ({ API }) => {
  const { vetId } = useParams();
  const { user } = useAuth();
  const [vet, setVet] = useState(null);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({ pet_name: "", date: "", time: "", reason: "" });
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const run = async () => {
      try {
        setLoading(true);
        const res = await axios.get(`${API}/vets`);
        const match = (res.data || []).find((item) => item.id === vetId);
        setVet(match || null);
      } catch {
        toast.error("Unable to fetch vet profile");
      } finally {
        setLoading(false);
      }
    };
    run();
  }, [API, vetId]);

  const submit = async (e) => {
    e.preventDefault();
    if (!user || user.role !== "adopter") {
      toast.error("Login as adopter to book an appointment");
      return;
    }
    try {
      setSubmitting(true);
      await axios.post(`${API}/appointments`, { ...form, vet_id: vetId });
      toast.success("Appointment booked successfully");
      setForm({ pet_name: "", date: "", time: "", reason: "" });
    } catch (error) {
      toast.error(error?.response?.data?.detail || "Booking failed");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <section className="mx-auto max-w-7xl px-4 py-10 sm:px-6"><div className="h-80 animate-pulse rounded-2xl bg-slate-200" /></section>;
  }

  if (!vet) {
    return <section className="mx-auto max-w-7xl px-4 py-10 sm:px-6"><div className="rounded-2xl border border-slate-200 bg-white p-6">Vet profile not found.</div></section>;
  }

  return (
    <section className="mx-auto grid w-full max-w-7xl gap-8 px-4 py-10 sm:px-6 lg:grid-cols-2">
      <article className="rounded-2xl border border-slate-200 bg-white p-5">
        <img src={vet.image || "https://images.unsplash.com/photo-1559839734-2b71ea197ec2?auto=format&fit=crop&w=900&q=80"} alt={vet.name} className="h-64 w-full rounded-xl object-cover" />
        <h1 className="mt-4 text-2xl font-extrabold text-slate-900">Dr. {vet.name}</h1>
        <p className="text-slate-600">{vet.specialization || "General Veterinary"}</p>
        <p className="text-sm text-slate-500">Clinic: {vet.clinic_name || "PetCare Partner Clinic"}</p>
        <p className="text-sm text-slate-500">Experience: {vet.experience_years || 6}+ years</p>
        <p className="text-sm text-slate-500">Location: {vet.location || "Mumbai"}</p>
        <p className="mt-2 font-semibold text-slate-900">Consultation Fee: Rs {vet.consultation_fee || 499}</p>
      </article>

      <form onSubmit={submit} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-6">
        <h2 className="text-xl font-bold text-slate-900">Book Appointment</h2>
        <Input value={form.pet_name} placeholder="Pet name" onChange={(e) => setForm((s) => ({ ...s, pet_name: e.target.value }))} required />
        <Input type="date" value={form.date} onChange={(e) => setForm((s) => ({ ...s, date: e.target.value }))} required />
        <Input type="time" value={form.time} onChange={(e) => setForm((s) => ({ ...s, time: e.target.value }))} required />
        <Textarea value={form.reason} placeholder="Symptoms / reason" onChange={(e) => setForm((s) => ({ ...s, reason: e.target.value }))} />
        <p className="rounded-lg bg-sky-50 p-3 text-xs text-sky-900">Provide accurate symptoms and pet history for better consultation outcomes.</p>
        <Button type="submit" disabled={submitting} className="rounded-xl bg-sky-600 text-white hover:bg-sky-700">{submitting ? "Booking..." : "Confirm Appointment"}</Button>
      </form>
    </section>
  );
};

export default VetDetailsPage;

