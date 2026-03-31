import "@/App.css";
import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { AuthProvider, useAuth } from "@/context/AuthContext";

import PublicLayout from "@/components/layout/PublicLayout";
import HomePage from "@/pages/Public/HomePage";
import AboutPage from "@/pages/Public/AboutPage";
import ContactPage from "@/pages/Public/ContactPage";
import FAQPage from "@/pages/Public/FAQPage";
import AuthComponent from "@/pages/Auth/AuthComponent";
import PetsListPage from "@/pages/Pets/PetsListPage";
import PetDetailsPage from "@/pages/Pets/PetDetailsPage";
import VetsListPage from "@/pages/Vets/VetsListPage";
import VetDetailsPage from "@/pages/Vets/VetDetailsPage";
import MatchingQuizPage from "@/pages/Matching/MatchingQuizPage";
import PetHealthAssistantPage from "@/pages/Health/PetHealthAssistantPage";
import FavoritesPage from "@/pages/User/FavoritesPage";
import NotificationsPage from "@/pages/User/NotificationsPage";
import ProfilePage from "@/pages/User/ProfilePage";
import AdopterDashboard from "@/pages/Dashboards/AdopterDashboard";
import ShelterDashboard from "@/pages/Dashboards/ShelterDashboard";
import VetDashboard from "@/pages/Dashboards/VetDashboard";
import AdminDashboard from "@/pages/Dashboards/AdminDashboard";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "http://localhost:8000";
const API = `${BACKEND_URL}/api`;

const RoleRoute = ({ role }) => {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== role) return <Navigate to="/" replace />;
  return <Outlet />;
};

const DashboardRedirect = () => {
  const { user } = useAuth();
  if (!user) return <Navigate to="/" replace />;
  if (user.role === "adopter") return <Navigate to="/adopter" replace />;
  if (user.role === "shelter") return <Navigate to="/shelter" replace />;
  if (user.role === "vet") return <Navigate to="/vet" replace />;
  return <Navigate to="/admin" replace />;
};

const AppRoutes = () => {
  const { user, login, logout, loading } = useAuth();

  if (loading) {
    return <div className="min-h-screen flex items-center justify-center bg-[#F9FAFB] text-slate-600">Loading...</div>;
  }

  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/contact" element={<ContactPage />} />
        <Route path="/faq" element={<FAQPage />} />
        <Route path="/pets" element={<PetsListPage API={API} />} />
        <Route path="/pets/:petId" element={<PetDetailsPage API={API} />} />
        <Route path="/vets" element={<VetsListPage API={API} />} />
        <Route path="/vets/:vetId" element={<VetDetailsPage API={API} />} />
        <Route path="/match" element={<MatchingQuizPage API={API} />} />
        <Route path="/health-assistant" element={<PetHealthAssistantPage API={API} />} />
        <Route path="/favorites" element={<FavoritesPage API={API} />} />
        <Route path="/notifications" element={<NotificationsPage API={API} />} />
        <Route path="/profile" element={<ProfilePage API={API} />} />
        <Route path="/dashboard" element={<DashboardRedirect />} />
      </Route>

      <Route
        path="/login"
        element={user ? <Navigate to="/dashboard" replace /> : <AuthComponent API={API} onLogin={login} initialMode="login" />}
      />
      <Route
        path="/register"
        element={user ? <Navigate to="/dashboard" replace /> : <AuthComponent API={API} onLogin={login} initialMode="register" />}
      />

      <Route element={<RoleRoute role="adopter" />}>
        <Route path="/adopter" element={<AdopterDashboard API={API} user={user} onLogout={logout} />} />
      </Route>
      <Route element={<RoleRoute role="shelter" />}>
        <Route path="/shelter" element={<ShelterDashboard API={API} user={user} onLogout={logout} />} />
      </Route>
      <Route element={<RoleRoute role="vet" />}>
        <Route path="/vet" element={<VetDashboard API={API} user={user} onLogout={logout} />} />
      </Route>
      <Route element={<RoleRoute role="admin" />}>
        <Route path="/admin" element={<AdminDashboard API={API} user={user} onLogout={logout} />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

function App() {
  return (
    <div className="App">
      <Toaster position="top-right" />
      <BrowserRouter>
        <AuthProvider API={API}>
          <AppRoutes />
        </AuthProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;
