import { useEffect, useState } from "react";
import axios from "axios";
import { Link, NavLink } from "react-router-dom";
import { Bell, Heart, PawPrint, UserCircle2 } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/button";
import { getNotifications } from "@/lib/localState";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "http://localhost:8000";
const API = `${BACKEND_URL}/api`;

const navItems = [
  { to: "/", label: "Home" },
  { to: "/pets", label: "Pets" },
  { to: "/vets", label: "Vets" },
  { to: "/match", label: "Find My Pet" },
  { to: "/health-assistant", label: "Health Assistant" },
  { to: "/faq", label: "FAQ" },
];

const PublicNavbar = () => {
  const { user, logout } = useAuth();
  const [unreadCount, setUnreadCount] = useState(() => {
    try {
      return getNotifications().filter((item) => !item.read).length;
    } catch {
      return 0;
    }
  });

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      if (!user) {
        try {
          setUnreadCount(getNotifications().filter((item) => !item.read).length);
        } catch {
          setUnreadCount(0);
        }
        return;
      }

      try {
        const res = await axios.get(`${API}/notifications/my`);
        if (cancelled) return;
        const unread = (Array.isArray(res.data) ? res.data : []).filter((item) => !item.read).length;
        setUnreadCount(unread);
      } catch {
        try {
          setUnreadCount(getNotifications().filter((item) => !item.read).length);
        } catch {
          setUnreadCount(0);
        }
      }
    };

    load();
    return () => {
      cancelled = true;
    };
  }, [user]);

  const dashboardPath = user
    ? user.role === "adopter"
      ? "/adopter"
      : user.role === "shelter"
      ? "/shelter"
      : user.role === "vet"
      ? "/vet"
      : "/admin"
    : null;

  return (
    <header className="sticky top-0 z-50 border-b border-slate-200/70 bg-white/90 backdrop-blur-xl">
      <div className="mx-auto flex w-full max-w-7xl items-center justify-between gap-6 px-4 py-3 sm:px-6">
        <Link to="/" className="flex items-center gap-2">
          <span className="rounded-xl bg-gradient-to-br from-[#F59E0B] to-[#FB7185] p-2 text-white">
            <PawPrint className="h-5 w-5" />
          </span>
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-sky-600">PetCare AI</p>
            <p className="text-lg font-bold text-slate-900">Adopt With Confidence</p>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 lg:flex">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `rounded-lg px-3 py-2 text-sm font-medium transition ${
                  isActive ? "bg-sky-100 text-sky-700" : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <Link to="/favorites" className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 hover:text-slate-900" aria-label="Favorites">
            <Heart className="h-5 w-5" />
          </Link>
          <Link to="/notifications" className="relative rounded-lg p-2 text-slate-600 hover:bg-slate-100 hover:text-slate-900" aria-label="Notifications">
            <Bell className="h-5 w-5" />
            {unreadCount > 0 && (
              <span className="absolute -right-0.5 -top-0.5 inline-flex h-4 min-w-4 items-center justify-center rounded-full bg-orange-500 px-1 text-[10px] font-bold text-white">
                {Math.min(unreadCount, 9)}
              </span>
            )}
          </Link>
          <Link to="/profile" className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 hover:text-slate-900" aria-label="Profile">
            <UserCircle2 className="h-5 w-5" />
          </Link>

          {user ? (
            <>
              <Link to={dashboardPath}>
                <Button className="rounded-xl bg-sky-600 text-white hover:bg-sky-700">Dashboard</Button>
              </Link>
              <Button variant="outline" className="rounded-xl" onClick={logout}>
                Logout
              </Button>
            </>
          ) : (
            <>
              <Link to="/login">
                <Button variant="outline" className="rounded-xl">Login</Button>
              </Link>
              <Link to="/register">
                <Button className="rounded-xl bg-orange-500 text-white hover:bg-orange-600">Get Started</Button>
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
};

export default PublicNavbar;
