import { useEffect, useState } from "react";
import axios from "axios";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";

const VetsListPage = ({ API }) => {
  const [vets, setVets] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const run = async () => {
      try {
        setLoading(true);
        const res = await axios.get(`${API}/vets`);
        setVets(res.data || []);
      } catch {
        toast.error("Unable to load veterinarians");
      } finally {
        setLoading(false);
      }
    };
    run();
  }, [API]);

  return (
    <section className="mx-auto w-full max-w-7xl px-4 py-10 sm:px-6">
      <h1 className="text-3xl font-extrabold text-slate-900">Veterinarian Network</h1>
      <p className="mt-2 text-slate-600">Book trusted veterinary care near you.</p>

      {loading ? (
        <div className="mt-8 grid gap-5 md:grid-cols-3">{Array.from({ length: 6 }).map((_, i) => <div key={i} className="h-64 animate-pulse rounded-2xl bg-slate-200" />)}</div>
      ) : vets.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center text-slate-600">
          No veterinarians are available right now.
        </div>
      ) : (
        <div className="mt-8 grid gap-5 md:grid-cols-3">
          {vets.map((vet) => (
            <article key={vet.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <img src={vet.image || "https://images.unsplash.com/photo-1612531385446-f7b6b4e33a19?auto=format&fit=crop&w=900&q=80"} alt={vet.name} className="h-44 w-full rounded-xl object-cover" />
              <div className="mt-4 flex items-center justify-between">
                <h3 className="text-lg font-bold text-slate-900">Dr. {vet.name}</h3>
                <Badge className="bg-emerald-100 text-emerald-700">Available</Badge>
              </div>
              <p className="text-sm text-slate-600">{vet.specialization || "General Veterinary"}</p>
              <p className="text-sm text-slate-500">{vet.location || "Mumbai"}</p>
              <p className="mt-2 text-sm font-semibold text-slate-900">Consultation: Rs {vet.consultation_fee || 499}</p>
              <Link to={`/vets/${vet.id}`}><Button className="mt-4 w-full rounded-xl bg-sky-600 text-white hover:bg-sky-700">Book Appointment</Button></Link>
            </article>
          ))}
        </div>
      )}
    </section>
  );
};

export default VetsListPage;

