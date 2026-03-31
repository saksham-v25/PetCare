import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const AuthComponent = ({ API, onLogin, initialMode = "login" }) => {
  const [isLogin, setIsLogin] = useState(initialMode !== "register");
  const [formData, setFormData] = useState({
    name: "",
    email: "",
    password: "",
    role: "adopter",
    location: "",
    specialization: "",
    shelter_name: ""
  });

  useEffect(() => {
    setIsLogin(initialMode !== "register");
  }, [initialMode]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const endpoint = isLogin ? "/auth/login" : "/auth/register";
      const normalizedEmail = formData.email.trim().toLowerCase();
      const payload = isLogin
        ? { email: normalizedEmail, password: formData.password }
        : { ...formData, email: normalizedEmail };
      const res = await axios.post(`${API}${endpoint}`, payload);
      
      toast.success(isLogin ? "Welcome back!" : "Registration successful!");
      onLogin(res.data.token, res.data.user);
    } catch (error) {
      if (!error.response) {
        toast.error("Backend is not reachable. Start API server on configured port.");
        return;
      }
      toast.error(error.response?.data?.detail || "Authentication failed");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F9FAFB] p-6" data-testid="auth-page">
      <Card className="w-full max-w-md app-card glass-card rounded-2xl">
        <CardHeader>
          <CardTitle className="text-3xl sm:text-4xl tracking-tight font-bold text-center text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>
            {isLogin ? "Welcome Back" : "Join PetCare"}
          </CardTitle>
          <CardDescription className="text-center">
            {isLogin ? "Sign in to your account" : "Create your account"}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            {!isLogin && (
              <>
                <Input
                  data-testid="auth-name-input"
                  placeholder="Full Name"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  required
                  className="input-field"
                />
                <Select value={formData.role} onValueChange={(val) => setFormData({ ...formData, role: val })}>
                  <SelectTrigger data-testid="auth-role-select" className="input-field">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="adopter">Adopter</SelectItem>
                    <SelectItem value="shelter">Shelter</SelectItem>
                    <SelectItem value="vet">Veterinarian</SelectItem>
                  </SelectContent>
                </Select>
                {formData.role === "vet" && (
                  <Input
                    data-testid="auth-specialization-input"
                    placeholder="Specialization"
                    value={formData.specialization}
                    onChange={(e) => setFormData({ ...formData, specialization: e.target.value })}
                    className="input-field"
                  />
                )}
                {formData.role === "shelter" && (
                  <Input
                    data-testid="auth-shelter-name-input"
                    placeholder="Shelter Name"
                    value={formData.shelter_name}
                    onChange={(e) => setFormData({ ...formData, shelter_name: e.target.value })}
                    className="input-field"
                  />
                )}
                <Input
                  data-testid="auth-location-input"
                  placeholder="Location"
                  value={formData.location}
                  onChange={(e) => setFormData({ ...formData, location: e.target.value })}
                  className="input-field"
                />
              </>
            )}
            <Input
              data-testid="auth-email-input"
              type="email"
              placeholder="Email"
              value={formData.email}
              onChange={(e) => setFormData({ ...formData, email: e.target.value })}
              required
              className="input-field"
            />
            <Input
              data-testid="auth-password-input"
              type="password"
              placeholder="Password"
              value={formData.password}
              onChange={(e) => setFormData({ ...formData, password: e.target.value })}
              required
              className="input-field"
            />
            <Button 
              data-testid="auth-submit-btn"
              type="submit" 
              className="w-full bg-[#F59E0B] text-white hover:bg-[#D97706] rounded-xl font-medium px-6 py-3"
            >
              {isLogin ? "Sign In" : "Sign Up"}
            </Button>
          </form>
          <p className="text-center mt-4 text-sm text-slate-500">
            {isLogin ? "Don't have an account? " : "Already have an account? "}
            <button
              type="button"
              data-testid="auth-toggle-btn"
              onClick={() => setIsLogin(!isLogin)}
              className="text-[#10B981] font-medium hover:underline"
            >
              {isLogin ? "Sign Up" : "Sign In"}
            </button>
          </p>
        </CardContent>
      </Card>
    </div>
  );
};

export default AuthComponent;
