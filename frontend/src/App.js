import { useState } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { AuthProvider, useAuth } from "@/context/AuthContext";

// Components
import LandingPage from "@/pages/Landing/LandingPage";
import AuthComponent from "@/pages/Auth/AuthComponent";
import AdopterDashboard from "@/pages/Dashboards/AdopterDashboard";
import ShelterDashboard from "@/pages/Dashboards/ShelterDashboard";
import VetDashboard from "@/pages/Dashboards/VetDashboard";
import AdminDashboard from "@/pages/Dashboards/AdminDashboard";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "http://localhost:8001";
const API = `${BACKEND_URL}/api`;

const AppRoutes = () => {
  const { user, login, logout, loading } = useAuth();
  const [showAuth, setShowAuth] = useState(false);

  if (loading) {
    return <div className="min-h-screen flex items-center justify-center bg-[#F9FAFB] text-slate-600">Loading...</div>;
  }

  return (
    <Routes>
      <Route path="/" element={
        !user ? (
          showAuth ? <AuthComponent API={API} onLogin={login} /> : <LandingPage onShowAuth={() => setShowAuth(true)} />
        ) : (
          user.role === "adopter" ? <Navigate to="/adopter" /> :
          user.role === "shelter" ? <Navigate to="/shelter" /> :
          user.role === "vet" ? <Navigate to="/vet" /> :
          user.role === "admin" ? <Navigate to="/admin" /> :
          <Navigate to="/" />
        )
      } />
      <Route path="/adopter" element={user?.role === "adopter" ? <AdopterDashboard API={API} user={user} onLogout={logout} /> : <Navigate to="/" />} />
      <Route path="/shelter" element={user?.role === "shelter" ? <ShelterDashboard API={API} user={user} onLogout={logout} /> : <Navigate to="/" />} />
      <Route path="/vet" element={user?.role === "vet" ? <VetDashboard API={API} user={user} onLogout={logout} /> : <Navigate to="/" />} />
      <Route path="/admin" element={user?.role === "admin" ? <AdminDashboard API={API} user={user} onLogout={logout} /> : <Navigate to="/" />} />
      <Route path="*" element={<Navigate to="/" />} />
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
