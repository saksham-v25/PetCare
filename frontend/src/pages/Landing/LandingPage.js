import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Heart, Calendar, Stethoscope, PawPrint } from "lucide-react";
import { motion } from "framer-motion";

const LandingPage = ({ onShowAuth }) => {
  return (
    <div className="app-container" data-testid="landing-page">
      {/* Header */}
      <header className="app-header sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 sm:px-8 md:px-12 py-4 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <PawPrint className="w-8 h-8 text-[#10B981]" />
            <h1 className="text-2xl font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>PetCare</h1>
          </div>
          <Button 
            data-testid="landing-get-started-btn"
            onClick={onShowAuth} 
            className="bg-[#F59E0B] text-white hover:bg-[#D97706] rounded-xl font-medium px-6 py-3"
          >
            Get Started
          </Button>
        </div>
      </header>

      {/* Hero Section */}
      <section className="hero-section py-24 sm:py-32">
        <div className="max-w-7xl mx-auto px-6 sm:px-8 md:px-12">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-12 items-center">
            <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }}>
              <h2 className="text-4xl sm:text-5xl lg:text-6xl tracking-tight font-bold text-slate-900 mb-6" style={{ fontFamily: "Poppins, sans-serif" }}>
                Find Your Perfect Pet Companion
              </h2>
              <p className="text-base leading-relaxed text-slate-600 mb-8">
                Connect with loving pets, schedule veterinary care, and get AI-powered recommendations for the perfect match.
              </p>
              <Button 
                data-testid="hero-get-started-btn"
                onClick={onShowAuth} 
                className="bg-[#F59E0B] text-white hover:bg-[#D97706] rounded-xl font-medium px-8 py-4 text-lg"
              >
                Start Your Journey
              </Button>
            </motion.div>
            <div className="relative">
              <img 
                src="https://images.pexels.com/photos/7516843/pexels-photo-7516843.jpeg" 
                alt="Happy pet owner with dog"
                className="rounded-2xl shadow-[0_4px_24px_rgba(43,45,66,0.04)] w-full h-[400px] object-cover"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-24 sm:py-32">
        <div className="max-w-7xl mx-auto px-6 sm:px-8 md:px-12">
          <h3 className="text-3xl sm:text-4xl tracking-tight font-bold text-slate-900 text-center mb-16" style={{ fontFamily: "Poppins, sans-serif" }}>
            Everything You Need
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              { icon: Heart, title: "Smart Matching", desc: "AI-powered pet recommendations based on your lifestyle" },
              { icon: Calendar, title: "Easy Booking", desc: "Schedule veterinary appointments with ease" },
              { icon: Stethoscope, title: "Health Tracking", desc: "Digital medical records and disease prediction" }
            ].map((feature, i) => (
              <motion.div key={i} whileHover={{ y: -6 }} transition={{ duration: 0.2 }}>
              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <feature.icon className="w-12 h-12 text-[#10B981] mb-4" />
                  <CardTitle className="text-xl sm:text-2xl tracking-tight font-semibold" style={{ fontFamily: "Poppins, sans-serif" }}>{feature.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-base leading-relaxed text-slate-600">{feature.desc}</p>
                </CardContent>
              </Card>
              </motion.div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
};

export default LandingPage;
