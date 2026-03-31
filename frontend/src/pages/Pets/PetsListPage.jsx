import { useCallback, useEffect, useMemo, useState } from "react";
import axios from "axios";
import { Link } from "react-router-dom";
import { Heart, MapPin } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { addNotification, getFavorites, setFavorites as persistFavorites } from "@/lib/localState";

const PetsListPage = ({ API }) => {
  const { user } = useAuth();
  const [pets, setPets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [favoriteIds, setFavoriteIds] = useState(() => getFavorites());
  const [breed, setBreed] = useState("");
  const [favoriteLoading, setFavoriteLoading] = useState(false);

  const loadFavorites = useCallback(async () => {
    if (!user) {
      setFavoriteIds(getFavorites());
      return;
    }
    try {
      const res = await axios.get(`${API}/favorites/pets`);
      setFavoriteIds((Array.isArray(res.data) ? res.data : []).map((pet) => pet.id).filter(Boolean));
    } catch {
      setFavoriteIds(getFavorites());
    }
  }, [API, user]);

  const fetchPets = useCallback(async () => {
    try {
      setLoading(true);
      const res = await axios.get(`${API}/pets`, { params: breed ? { breed } : {} });
      setPets(res.data || []);
    } catch {
      toast.error("Unable to load pets");
    } finally {
      setLoading(false);
    }
  }, [API, breed]);

  useEffect(() => {
    fetchPets();
  }, [fetchPets]);

  useEffect(() => {
    loadFavorites();
  }, [loadFavorites]);

  const visiblePets = useMemo(() => pets, [pets]);

  const toggleFavorite = async (petId) => {
    const exists = favoriteIds.includes(petId);
    const next = exists ? favoriteIds.filter((id) => id !== petId) : [...favoriteIds, petId];
    setFavoriteLoading(true);
    try {
      if (user) {
        if (exists) {
          await axios.delete(`${API}/pets/${petId}/favorite`);
        } else {
          await axios.post(`${API}/pets/${petId}/favorite`);
        }
      } else {
        persistFavorites(next);
        addNotification(exists ? "Removed pet from favorites" : "Added pet to favorites", "info");
      }
      setFavoriteIds(next);
      toast.success(exists ? "Removed from favorites" : "Added to favorites");
    } catch (error) {
      toast.error(error.response?.data?.detail || "Could not update favorites");
    } finally {
      setFavoriteLoading(false);
    }
  };

  return (
    <section className="mx-auto w-full max-w-7xl px-4 py-10 sm:px-6">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900">Pet Listing</h1>
          <p className="text-slate-600">Discover verified pets available for adoption.</p>
        </div>
        <div className="flex gap-2">
          <Input placeholder="Filter by breed" value={breed} onChange={(e) => setBreed(e.target.value)} className="w-52" />
          <Button onClick={fetchPets} className="rounded-xl bg-sky-600 text-white hover:bg-sky-700">Apply</Button>
        </div>
      </div>

      {loading ? (
        <div className="grid gap-5 md:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => <div key={i} className="h-80 animate-pulse rounded-2xl bg-slate-200" />)}
        </div>
      ) : visiblePets.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-slate-600">No pets found for this filter.</div>
      ) : (
        <div className="grid gap-5 md:grid-cols-3">
          {visiblePets.map((pet) => {
            const isFavorite = favoriteIds.includes(pet.id);
            const price = pet.adoption_fee ?? pet.price_inr ?? 999;
            return (
              <article key={pet.id} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-md">
                <div className="relative">
                  <img src={pet.image || "https://images.unsplash.com/photo-1517849845537-4d257902454a?auto=format&fit=crop&w=900&q=80"} alt={pet.name} className="h-48 w-full object-cover" />
                  <span className="absolute left-3 top-3 rounded-full bg-orange-500 px-3 py-1 text-xs font-bold text-white">₹{price}</span>
                  <button
                    type="button"
                    disabled={favoriteLoading}
                    onClick={() => toggleFavorite(pet.id)}
                    className="absolute right-3 top-3 rounded-full bg-white/95 p-2 text-slate-700"
                  >
                    <Heart className={`h-4 w-4 ${isFavorite ? "fill-orange-500 text-orange-500" : ""}`} />
                  </button>
                </div>
                <div className="space-y-2 p-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-lg font-bold text-slate-900">{pet.name}</h3>
                    <span className="rounded-full bg-sky-100 px-2 py-1 text-[11px] font-semibold text-sky-700">{pet.compatibility || "86% Match"}</span>
                  </div>
                  <p className="text-sm text-slate-600">{pet.breed} • {pet.age} years • {pet.gender}</p>
                  <p className="inline-flex items-center gap-1 text-xs text-slate-500"><MapPin className="h-3.5 w-3.5" /> {pet.location || "Mumbai"}</p>
                  <div className="flex gap-2 pt-2">
                    <Link className="flex-1" to={`/pets/${pet.id}`}><Button className="w-full rounded-xl bg-orange-500 text-white hover:bg-orange-600">Adopt</Button></Link>
                    <Link className="flex-1" to={`/pets/${pet.id}`}><Button variant="outline" className="w-full rounded-xl">Details</Button></Link>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
};

export default PetsListPage;
