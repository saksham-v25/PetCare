import { useEffect, useState } from "react";
import axios from "axios";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { addNotification, getFavorites, setFavorites as persistFavorites } from "@/lib/localState";

const FavoritesPage = ({ API }) => {
  const { user } = useAuth();
  const [pets, setPets] = useState([]);
  const [favoriteIds, setFavoriteIds] = useState(() => getFavorites());
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      try {
        setLoading(true);
        if (user) {
          const res = await axios.get(`${API}/favorites/pets`);
          if (cancelled) return;
          const docs = Array.isArray(res.data) ? res.data : [];
          setPets(docs);
          setFavoriteIds(docs.map((pet) => pet.id).filter(Boolean));
          return;
        }

        const ids = getFavorites();
        setFavoriteIds(ids);
        if (!ids.length) {
          setPets([]);
          return;
        }
        const calls = ids.map((id) => axios.get(`${API}/pets/${id}`).then((res) => res.data).catch(() => null));
        const result = await Promise.all(calls);
        if (cancelled) return;
        setPets(result.filter(Boolean));
      } catch (error) {
        if (!cancelled) {
          toast.error(error.response?.data?.detail || "Unable to load favorites");
          const ids = getFavorites();
          setFavoriteIds(ids);
          if (!ids.length) {
            setPets([]);
            return;
          }
          const calls = ids.map((id) => axios.get(`${API}/pets/${id}`).then((res) => res.data).catch(() => null));
          const result = await Promise.all(calls);
          if (!cancelled) {
            setPets(result.filter(Boolean));
          }
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    load();
    return () => {
      cancelled = true;
    };
  }, [API, user]);

  const remove = async (petId) => {
    const next = favoriteIds.filter((id) => id !== petId);
    try {
      if (user) {
        await axios.delete(`${API}/pets/${petId}/favorite`);
      } else {
        persistFavorites(next);
        addNotification("Removed pet from favorites", "info");
      }
      setFavoriteIds(next);
      setPets((prev) => prev.filter((pet) => pet.id !== petId));
      toast.success("Removed from favorites");
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to update favorites");
    }
  };

  return (
    <section className="mx-auto w-full max-w-7xl px-4 py-10 sm:px-6">
      <h1 className="text-3xl font-extrabold text-slate-900">Saved Favorites</h1>
      <p className="mt-2 text-slate-600">Your bookmarked pets for quick access.</p>

      {loading ? (
        <div className="mt-8 grid gap-5 md:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => <div key={i} className="h-64 animate-pulse rounded-2xl bg-slate-200" />)}
        </div>
      ) : pets.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <p className="text-slate-600">No favorites yet. Save pets while browsing to see them here.</p>
          <Link to="/pets"><Button className="mt-4 rounded-xl bg-orange-500 text-white hover:bg-orange-600">Browse Pets</Button></Link>
        </div>
      ) : (
        <div className="mt-8 grid gap-5 md:grid-cols-3">
          {pets.map((pet) => (
            <article key={pet.id} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <img src={pet.image || "https://images.unsplash.com/photo-1517849845537-4d257902454a?auto=format&fit=crop&w=900&q=80"} alt={pet.name} className="h-44 w-full rounded-xl object-cover" />
              <h3 className="mt-3 text-lg font-bold text-slate-900">{pet.name}</h3>
              <p className="text-sm text-slate-600">{pet.breed} • {pet.age} years</p>
              <div className="mt-3 flex gap-2">
                <Link className="flex-1" to={`/pets/${pet.id}`}><Button className="w-full rounded-xl bg-sky-600 text-white hover:bg-sky-700">View</Button></Link>
                <Button variant="outline" className="rounded-xl" onClick={() => remove(pet.id)}>Remove</Button>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
};

export default FavoritesPage;
