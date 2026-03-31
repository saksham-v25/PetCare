import { useState, useEffect, useMemo } from "react";
import { motion } from "framer-motion";
import axios from "axios";
import { toast } from "sonner";
import { jsPDF } from "jspdf";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import PetCard from "@/components/ui/PetCard";
import PetDetailsModal from "@/components/ui/PetDetailsModal";
import AppointmentModal from "@/components/ui/AppointmentModal";
import AIDialogs from "@/components/ui/AIDialogs";
import { Stethoscope, PawPrint, LogOut, ShieldAlert, House, CheckCheck, SearchX, Loader2, QrCode, FileDown } from "lucide-react";
import Chat from "@/components/Chat";
import MapView from "@/components/MapView";
import StatusBadge from "@/components/ui/StatusBadge";
import AdopterQR from "@/features/adoption/components/AdopterQR";
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from "chart.js";
import { Doughnut } from "react-chartjs-2";
import { buildChatRoomId } from "@/lib/chatRoom";
import { PRICING, startPaymentFlow } from "@/lib/payments";
import { getDogBreedsViaBackend } from "@/lib/dogApi";
/* eslint-disable react-hooks/exhaustive-deps */

ChartJS.register(ArcElement, Tooltip, Legend);

/**
 * AdopterDashboard Component
 * Handles pet browsing, filtering, AI matching, and appointments for Adopters.
 */
const AdopterDashboard = ({ API, user, onLogout }) => {
  const [pets, setPets] = useState([]);
  const [vets, setVets] = useState([]);
  const [myRequests, setMyRequests] = useState([]);
  const [myAppointments, setMyAppointments] = useState([]);
  const [petsLoading, setPetsLoading] = useState(false);
  const [filters, setFilters] = useState({ breed: "", age: "", status: "available" });
  const [showAIDialog, setShowAIDialog] = useState(false);
  const [showDiseaseDialog, setShowDiseaseDialog] = useState(false);
  const [showTriageDialog, setShowTriageDialog] = useState(false);
  const [showSafeHomeDialog, setShowSafeHomeDialog] = useState(false);
  const [showPassportDialog, setShowPassportDialog] = useState(false);
  const [aiPrefs, setAiPrefs] = useState({});
  const [diseaseInput, setDiseaseInput] = useState({ symptoms: "", pet_age: 1, breed: "" });
  const [triageInput, setTriageInput] = useState({ symptoms: "", pet_age: 1, breed: "", duration_hours: 0, appetite_change: "", energy_level: "", additional_notes: "" });
  const [safeHomeInput, setSafeHomeInput] = useState({ pet_type: "", pet_age: 1, home_description: "", hazards_observed: "", rooms: "", video_notes: "" });
  const [aiResult, setAiResult] = useState(null);
  const [triageResult, setTriageResult] = useState("");
  const [safeHomeResult, setSafeHomeResult] = useState("");
  const [passportData, setPassportData] = useState(null);
  const [myCheckIns, setMyCheckIns] = useState([]);
  const [checkInPhotos, setCheckInPhotos] = useState({});
  const [safeHomeVideoFile, setSafeHomeVideoFile] = useState(null);
  const [nearbyShelters, setNearbyShelters] = useState([]);
  const [nearbyVets, setNearbyVets] = useState([]);
  const [nearbyPois, setNearbyPois] = useState([]);
  const [userCoords, setUserCoords] = useState(null);
  const [activeChat, setActiveChat] = useState(null);
  const [nearbyLoading, setNearbyLoading] = useState(false);
  const [nearbyStatus, setNearbyStatus] = useState("");
  const [applyingPetId, setApplyingPetId] = useState(null);
  const [diseaseStep, setDiseaseStep] = useState(1);
  const [diseaseLoading, setDiseaseLoading] = useState(false);
  const [diseaseConfidence, setDiseaseConfidence] = useState(0);
  const [showPickupQRFor, setShowPickupQRFor] = useState(null);
  const [medicalRecordsByPetId, setMedicalRecordsByPetId] = useState({});
  const [activeTab, setActiveTab] = useState("browse");
  const [activeAiTab, setActiveAiTab] = useState("disease");
  const [diseasePrimaryLabel, setDiseasePrimaryLabel] = useState("Primary Condition");
  const [triageCategory, setTriageCategory] = useState("MONITOR");
  const [emergencyHospitals, setEmergencyHospitals] = useState([]);
  const [homeSafetyScore, setHomeSafetyScore] = useState(null);
  const [homeHazards, setHomeHazards] = useState([]);
  const [homeSuitability, setHomeSuitability] = useState("Pending");
  const [homeActionItems, setHomeActionItems] = useState([]);
  const [homeApproved, setHomeApproved] = useState(false);
  const [safeHomePreviewUrl, setSafeHomePreviewUrl] = useState("");
  const [diseaseThinkingIdx, setDiseaseThinkingIdx] = useState(0);
  const [triageThinkingIdx, setTriageThinkingIdx] = useState(0);
  const [safeThinkingIdx, setSafeThinkingIdx] = useState(0);
  const [triageLoading, setTriageLoading] = useState(false);
  const [safeHomeLoading, setSafeHomeLoading] = useState(false);
  const [payments, setPayments] = useState([]);
  const [payingRequestId, setPayingRequestId] = useState(null);
  const [selectedAdoptionPlan, setSelectedAdoptionPlan] = useState(PRICING.adopter[0].plan_code);
  const [dogApiBreeds, setDogApiBreeds] = useState([]);
  const [dogApiLoading, setDogApiLoading] = useState(false);
  const [selectedPet, setSelectedPet] = useState(null);
  const [secureAdoptionProcessing, setSecureAdoptionProcessing] = useState(false);

  const fileToBase64 = (file) =>
    new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });

  const symptomTags = [
    "Vomiting",
    "Lethargy",
    "Loss Of Appetite",
    "Diarrhea",
    "Coughing",
    "Fever",
    "Difficulty Breathing",
    "Seizure",
  ];

  const thinkingMessages = [
    "Scanning for hazards...",
    "Comparing against breed history...",
    "Consulting veterinary database...",
  ];
  const famousBreeds = [
    "Labrador Retriever",
    "Golden Retriever",
    "German Shepherd",
    "Poodle",
    "Beagle",
    "Rottweiler",
    "Siberian Husky",
    "French Bulldog",
    "Pug",
    "Shih Tzu",
  ];

  const extractPrimaryCondition = (text = "") => {
    const firstLine = String(text).split("\n").map((line) => line.trim()).find(Boolean) || "";
    const cleaned = firstLine
      .replace(/^[-*0-9.)\s]+/, "")
      .replace(/^possible diseases?:?/i, "")
      .replace(/^top\s*\d+[:\-]?/i, "")
      .trim();
    return cleaned || "Primary Condition";
  };

  const parseSafeHomeReport = (text = "") => {
    const normalized = String(text || "");
    const hazardsMatch = normalized.match(/hazards?\s*(detected|found)?\s*[:\-]?\s*(\d+)/i);
    const scoreMatch = normalized.match(/safety\s*score\s*[:\-]?\s*(\d{1,3})/i);
    const suitabilityMatch = normalized.match(/suitability\s*[:\-]?\s*([A-Za-z ]{3,20})/i);

    const bulletHazards = normalized
      .split("\n")
      .map((line) => line.trim())
      .filter((line) => /^[-*]\s+/.test(line))
      .slice(0, 4)
      .map((line) => line.replace(/^[-*]\s+/, ""));

    const actionLines = normalized
      .split("\n")
      .map((line) => line.trim())
      .filter((line) => /install|remove|secure|avoid|proceed|fix|cover|block/i.test(line))
      .slice(0, 4);

    const score = scoreMatch ? Math.min(100, Math.max(0, parseInt(scoreMatch[1], 10))) : 65;
    const hazardsCount = hazardsMatch ? parseInt(hazardsMatch[2], 10) : bulletHazards.length;
    const suitability = suitabilityMatch ? suitabilityMatch[1].trim() : score >= 80 ? "High" : score >= 60 ? "Medium" : "Low";

    return {
      score,
      hazards: bulletHazards.length ? bulletHazards : hazardsCount ? [`Hazards detected: ${hazardsCount}`] : [],
      suitability,
      actionItems: actionLines.length ? actionLines : ["Install balcony netting and remove toxic plants to proceed with adoption."],
    };
  };

  // Intentionally tied to filter changes to refresh dashboard datasets.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    fetchPets();
    fetchVets();
    fetchMyRequests();
    fetchMyAppointments();
    fetchMyCheckIns();
    fetchMyPayments();
    fetchNearby(true).catch(() => {});
  }, [filters]);

  useEffect(() => {
    const deliveredPetIds = myRequests
      .filter((req) => req.status === "delivered" || req.delivered_at)
      .map((req) => req.pet_id)
      .filter(Boolean);
    if (!deliveredPetIds.length) {
      return;
    }
    deliveredPetIds.forEach(async (petId) => {
      if (medicalRecordsByPetId[petId]) {
        return;
      }
      try {
        const res = await axios.get(`${API}/medical-records/pet/${petId}`);
        setMedicalRecordsByPetId((prev) => ({ ...prev, [petId]: res.data || [] }));
      } catch (error) {
        setMedicalRecordsByPetId((prev) => ({ ...prev, [petId]: [] }));
      }
    });
  }, [API, medicalRecordsByPetId, myRequests]);

  useEffect(() => {
    if (!diseaseLoading) return undefined;
    const timer = setInterval(() => setDiseaseThinkingIdx((idx) => (idx + 1) % thinkingMessages.length), 1300);
    return () => clearInterval(timer);
  }, [diseaseLoading, thinkingMessages.length]);

  useEffect(() => {
    if (!triageLoading) return undefined;
    const timer = setInterval(() => setTriageThinkingIdx((idx) => (idx + 1) % thinkingMessages.length), 1300);
    return () => clearInterval(timer);
  }, [thinkingMessages.length, triageLoading]);

  useEffect(() => {
    if (!safeHomeLoading) return undefined;
    const timer = setInterval(() => setSafeThinkingIdx((idx) => (idx + 1) % thinkingMessages.length), 1300);
    return () => clearInterval(timer);
  }, [safeHomeLoading, thinkingMessages.length]);

  const fetchPets = async () => {
    setPetsLoading(true);
    try {
      const cleanFilters = Object.fromEntries(
        Object.entries(filters).filter(([_, v]) => v !== "" && v !== null && v !== undefined)
      );
      const res = await axios.get(`${API}/pets`, { params: cleanFilters });
      setPets(res.data);
    } catch (error) {
      toast.error("Failed to load pets");
    } finally {
      setPetsLoading(false);
    }
  };

  const fetchVets = async () => {
    const res = await axios.get(`${API}/vets`);
    setVets(res.data);
  };

  const fetchMyRequests = async () => {
    const res = await axios.get(`${API}/adoption-requests/my-requests`);
    setMyRequests(res.data);
  };

  const fetchMyAppointments = async () => {
    const res = await axios.get(`${API}/appointments/my-appointments`);
    setMyAppointments(res.data);
  };

  const fetchMyCheckIns = async () => {
    try {
      const res = await axios.get(`${API}/adoption-checkins/my`);
      setMyCheckIns(res.data);
    } catch (error) {
      // no-op for older backend states
    }
  };

  const fetchMyPayments = async () => {
    try {
      const res = await axios.get(`${API}/payments/my`);
      setPayments(res.data?.payments || []);
    } catch (error) {
      setPayments([]);
    }
  };

  useEffect(() => {
    const query = String(filters.breed || "").trim();
    if (!query) {
      setDogApiBreeds([]);
      setDogApiLoading(false);
      return undefined;
    }

    const timer = setTimeout(async () => {
      try {
        setDogApiLoading(true);
        const breeds = await getDogBreedsViaBackend({ API, limit: 12, page: 0, q: query });
        setDogApiBreeds(breeds);
      } catch (error) {
        setDogApiBreeds([]);
      } finally {
        setDogApiLoading(false);
      }
    }, 300);

    return () => clearTimeout(timer);
  }, [API, filters.breed]);

  const fetchNearby = async (forceMumbai = false) => {
    const MUMBAI_COORDS = { lat: 19.0760, lng: 72.8777 };
    const runFetch = async (lat, lng) => {
      const params = lat != null && lng != null ? { lat, lng, radius_km: 50 } : {};
      const [sheltersRes, vetsRes] = await Promise.all([
        axios.get(`${API}/nearby/shelters`, { params }),
        axios.get(`${API}/nearby/vets`, { params }),
      ]);
      setNearbyShelters(sheltersRes.data);
      setNearbyVets(vetsRes.data);

      const poiLat = lat ?? MUMBAI_COORDS.lat;
      const poiLng = lng ?? MUMBAI_COORDS.lng;
      try {
        const [vetPoiRes, shelterPoiRes] = await Promise.all([
          axios.get(`${API}/nearby/locationiq`, { params: { lat: poiLat, lng: poiLng, poi_type: "veterinary", radius_m: 5000 } }),
          axios.get(`${API}/nearby/locationiq`, { params: { lat: poiLat, lng: poiLng, poi_type: "animal_shelter", radius_m: 5000 } }),
        ]);
        const mergedPois = [...(vetPoiRes.data.results || []), ...(shelterPoiRes.data.results || [])];
        setNearbyPois(mergedPois);
        setNearbyStatus(`Showing ${mergedPois.length} nearby places around Mumbai (5km).`);
      } catch (error) {
        setNearbyPois([]);
        const msg = error?.response?.data?.detail || "Could not fetch nearby POIs from LocationIQ.";
        setNearbyStatus(msg);
      }
    };

    if (forceMumbai) {
      setUserCoords(MUMBAI_COORDS);
      await runFetch(MUMBAI_COORDS.lat, MUMBAI_COORDS.lng);
      return;
    }

    if (navigator.geolocation) {
      await new Promise((resolve) => {
        navigator.geolocation.getCurrentPosition(
          async (position) => {
            const lat = position.coords.latitude;
            const lng = position.coords.longitude;
            setUserCoords({ lat, lng });
            await runFetch(lat, lng);
            resolve();
          },
          async () => {
            setUserCoords(MUMBAI_COORDS);
            await runFetch(MUMBAI_COORDS.lat, MUMBAI_COORDS.lng);
            resolve();
          }
        );
      });
      return;
    }

    setUserCoords(MUMBAI_COORDS);
    await runFetch(MUMBAI_COORDS.lat, MUMBAI_COORDS.lng);
  };

  const handleSearchNearby = async () => {
    try {
      setNearbyLoading(true);
      await fetchNearby(true);
      toast.success("Nearby locations updated on map");
    } catch (error) {
      toast.error("Failed to search nearby locations");
    } finally {
      setNearbyLoading(false);
    }
  };

  const fetchEmergencyHospitals = async () => {
    try {
      const mumbai = { lat: 19.076, lng: 72.8777 };
      const res = await axios.get(`${API}/nearby/locationiq`, {
        params: {
          lat: mumbai.lat,
          lng: mumbai.lng,
          poi_type: "veterinary",
          radius_m: 12000,
        },
      });
      const hospitals = (res.data?.results || [])
        .filter((item) => item?.coordinates)
        .sort((a, b) => (a.distance_m || Number.MAX_SAFE_INTEGER) - (b.distance_m || Number.MAX_SAFE_INTEGER))
        .slice(0, 3);
      setEmergencyHospitals(hospitals);
      setNearbyPois(hospitals);
      setUserCoords(mumbai);
      setNearbyStatus(`Emergency mode: showing ${hospitals.length} nearby vet hospitals in Mumbai.`);
      setActiveTab("map");
    } catch (error) {
      setEmergencyHospitals([]);
      toast.error("Could not fetch emergency nearby hospitals");
    }
  };

  const toggleSymptomTag = (tag) => {
    const existing = diseaseInput.symptoms
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);
    const hasTag = existing.some((item) => item.toLowerCase() === tag.toLowerCase());
    const next = hasTag
      ? existing.filter((item) => item.toLowerCase() !== tag.toLowerCase())
      : [...existing, tag];
    setDiseaseInput({ ...diseaseInput, symptoms: next.join(", ") });
  };

  const applyForAdoption = async (petId) => {
    try {
      setApplyingPetId(petId);
      await axios.post(`${API}/adoption-requests`, { pet_id: petId, message: "I'd love to adopt!" });
      toast.success("Application submitted!");
      fetchMyRequests();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to apply");
    } finally {
      setApplyingPetId(null);
    }
  };

  const runMockSecureAdoption = async (pet) => {
    if (!pet?.id) return;
    try {
      setSecureAdoptionProcessing(true);
      await axios.post(`${API}/adoption/mock-secure-adoption/${pet.id}`);
      toast.success("Secure adoption successful");
      setSelectedPet(null);
      await fetchPets();
      await fetchMyRequests();
    } catch (error) {
      toast.error(error?.response?.data?.detail || "Secure adoption failed");
    } finally {
      setSecureAdoptionProcessing(false);
    }
  };

  const openShelterChat = (selectedPet) => {
    const linkedRequest = myRequests.find((req) => req.pet_id === selectedPet.id);
    if (!linkedRequest) {
      toast.error("Apply first to start chat with this shelter");
      return;
    }
    const shelterId = selectedPet.shelter_id || linkedRequest?.pet?.shelter_id;
    const adopterId = user.id || user.user_id;
    const roomId = buildChatRoomId(shelterId, adopterId);
    if (!roomId) {
      toast.error("Chat is unavailable for this pet right now");
      return;
    }
    setActiveChat({
      room: roomId,
      roomName: selectedPet?.shelter?.shelter_name || selectedPet?.shelter?.name || "Shelter",
    });
  };

  const cancelAdoptionRequest = async (requestId) => {
    try {
      await axios.put(`${API}/adoption-requests/${requestId}/cancel`);
      toast.success("Adoption request cancelled");
      fetchMyRequests();
      fetchPets();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to cancel request");
    }
  };

  const payAdoptionFee = async (requestId) => {
    try {
      setPayingRequestId(requestId);
      const selectedPlan = PRICING.adopter.find((plan) => plan.plan_code === selectedAdoptionPlan) || PRICING.adopter[0];
      await startPaymentFlow({
        API,
        planCode: selectedPlan.plan_code,
        entityId: requestId,
        user,
        title: "PetCare Adoption Fee",
        description: `${selectedPlan.label} - Rs ${selectedPlan.amount_inr}`,
        onSuccess: async () => {
          toast.success("Payment successful");
          await fetchMyRequests();
          await fetchMyPayments();
        },
      });
    } catch (error) {
      toast.error(error?.response?.data?.detail || error?.message || "Payment failed");
    } finally {
      setPayingRequestId(null);
    }
  };

  const bookAppointment = async (data) => {
    try {
      await axios.post(`${API}/appointments`, data);
      toast.success("Appointment booked!");
      fetchMyAppointments();
    } catch (error) {
      toast.error("Failed to book appointment");
    }
  };

  const cancelAppointment = async (appointmentId) => {
    try {
      await axios.put(`${API}/appointments/${appointmentId}/cancel`);
      toast.success("Appointment cancelled");
      fetchMyAppointments();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to cancel appointment");
    }
  };

  const getAIRecommendations = async () => {
    try {
      const res = await axios.post(`${API}/ai/smart-match`, aiPrefs);
      setAiResult(res.data);
      toast.success("Smart matches generated!");
    } catch (error) {
      toast.error("AI service unavailable");
    }
  };

  const predictDisease = async () => {
    try {
      setDiseaseLoading(true);
      const res = await axios.post(`${API}/ai/predict-disease`, diseaseInput);
      setAiResult(res.data);
      setDiseaseConfidence(typeof res.data?.urgency_score === "number" ? res.data.urgency_score : 80);
      setDiseasePrimaryLabel(extractPrimaryCondition(res?.data?.summary || res?.data?.prediction || ""));
      toast.success("Pet health guidance ready!");
    } catch (error) {
      toast.error("Health guidance request failed");
    } finally {
      setDiseaseLoading(false);
    }
  };

  const runTriage = async () => {
    try {
      setTriageLoading(true);
      const payload = { ...triageInput, duration_hours: triageInput.duration_hours || null };
      const res = await axios.post(`${API}/ai/triage`, payload);
      const triageText = [
        `Level: ${res.data.level || "N/A"}`,
        `Category: ${res.data.category || "N/A"}`,
        "",
        res.data.triage || "",
        "",
        ...(Array.isArray(res.data.actions) ? ["Recommended Actions:", ...res.data.actions.map((a) => `- ${a}`)] : []),
        ...(res.data.vet_on_call ? ["", `Vet-on-Call: ${res.data.vet_on_call}`] : []),
        ...(res.data.route_url ? [`Route: ${res.data.route_url}`] : []),
      ].join("\n");
      setTriageResult(triageText);
      const category = res.data.category || "MONITOR";
      setTriageCategory(category);
      if (category === "EMERGENCY") {
        await fetchEmergencyHospitals();
      }
      toast.success("Triage complete!");
      setShowTriageDialog(true);
    } catch (error) {
      toast.error(error.response?.data?.detail || "Triage failed");
    } finally {
      setTriageLoading(false);
    }
  };

  const runSafeHomeAnalysis = async () => {
    try {
      setSafeHomeLoading(true);
      const formData = new FormData();
      formData.append("pet_type", safeHomeInput.pet_type);
      formData.append("pet_age", String(safeHomeInput.pet_age || 1));
      formData.append("home_description", safeHomeInput.home_description);
      formData.append("hazards_observed", safeHomeInput.hazards_observed || "");
      formData.append("rooms", safeHomeInput.rooms || "");
      formData.append("video_notes", safeHomeInput.video_notes || "");
      if (safeHomeVideoFile) {
        formData.append("video_file", safeHomeVideoFile);
      }
      const res = await axios.post(`${API}/ai/safe-home`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setSafeHomeResult(res.data.analysis);
      const parsed = parseSafeHomeReport(res.data.analysis || "");
      setHomeSafetyScore(parsed.score);
      setHomeHazards(parsed.hazards);
      setHomeSuitability(parsed.suitability);
      setHomeActionItems(parsed.actionItems);
      const approved = parsed.score >= 80 && parsed.hazards.length <= 1;
      setHomeApproved(approved);
      toast.success("Safe-home analysis complete!");
      setShowSafeHomeDialog(true);
    } catch (error) {
      toast.error(error.response?.data?.detail || "Safe-home analysis failed");
    } finally {
      setSafeHomeLoading(false);
    }
  };

  const fetchPassport = async (petId) => {
    try {
      const res = await axios.get(`${API}/pets/${petId}/passport`);
      setPassportData(res.data);
      setShowPassportDialog(true);
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to load passport");
    }
  };

  const completeCheckIn = async (checkinId) => {
    try {
      const photoFile = checkInPhotos[checkinId];
      const photoBase64 = photoFile ? await fileToBase64(photoFile) : null;
      await axios.put(`${API}/adoption-checkins/${checkinId}/complete`, {
        notes: "Completed from dashboard",
        photo_base64: photoBase64,
        photo_filename: photoFile?.name || null,
      });
      toast.success("Check-in marked complete");
      fetchMyCheckIns();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to complete check-in");
    }
  };

  const downloadCertificate = (request) => {
    const pet = request?.pet || {};
    const doc = new jsPDF();
    doc.setFontSize(18);
    doc.text("Digital Pet Adoption Certificate", 14, 20);
    doc.setFontSize(12);
    doc.text(`Certificate ID: CERT-${(request?.id || "").slice(0, 8).toUpperCase()}`, 14, 34);
    doc.text(`Owner: ${user.name}`, 14, 44);
    doc.text(`Pet Name: ${pet.name || "N/A"}`, 14, 54);
    doc.text(`Breed: ${pet.breed || "N/A"}`, 14, 64);
    doc.text(`Adoption Request: ${request?.id || "N/A"}`, 14, 74);
    doc.text(`Delivered At: ${request?.delivered_at || "N/A"}`, 14, 84);
    doc.text("This document certifies legal handover of pet ownership.", 14, 98);
    doc.save(`pet-passport-${(pet.name || "certificate").toLowerCase()}.pdf`);
  };

  const selectedSymptoms = diseaseInput.symptoms
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
  const diseaseGaugeData = useMemo(
    () => ({
      labels: ["Probability", "Remaining"],
      datasets: [
        {
          data: [diseaseConfidence, 100 - diseaseConfidence],
          backgroundColor: ["#F59E0B", "#E2E8F0"],
          borderWidth: 0,
          cutout: "72%",
        },
      ],
    }),
    [diseaseConfidence]
  );
  const healthGuidanceData = aiResult && (aiResult.urgency_level || aiResult.disclaimer || aiResult.possible_concerns)
    ? aiResult
    : null;

  const deliveredRequests = myRequests.filter((req) => req.status === "delivered" || req.delivered_at);
  const hasDeliveredPets = deliveredRequests.length > 0;

  return (
    <div className="app-container" data-testid="adopter-dashboard">
      {/* Header */}
      <header className="app-header sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 sm:px-8 md:px-12 py-4 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <PawPrint className="w-8 h-8 text-[#10B981]" />
            <h1 className="text-2xl font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>PetCare</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-sm text-slate-500">Welcome, {user.name}</span>
            {homeApproved && (
              <span className="status-pill status-pill-green">Safe Home Verified</span>
            )}
            <Button 
              data-testid="logout-btn"
              onClick={onLogout} 
              variant="ghost" 
              size="sm"
              className="text-slate-700 hover:bg-slate-100 rounded-xl"
            >
              <LogOut className="w-4 h-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-8 sm:px-10 md:px-12 py-12">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="bg-white border border-[#DBE4EE] rounded-xl p-1">
            {hasDeliveredPets && <TabsTrigger value="my-pet" data-testid="tab-my-pet">My Pet Passport</TabsTrigger>}
            <TabsTrigger value="browse" data-testid="tab-browse">Browse Pets</TabsTrigger>
            <TabsTrigger value="requests" data-testid="tab-requests">My Applications</TabsTrigger>
            <TabsTrigger value="appointments" data-testid="tab-appointments">Appointments</TabsTrigger>
            <TabsTrigger value="billing" data-testid="tab-billing">Billing</TabsTrigger>
            <TabsTrigger value="map" data-testid="tab-map">Map View</TabsTrigger>
            <TabsTrigger value="ai" data-testid="tab-ai">AI Tools</TabsTrigger>
          </TabsList>

          {hasDeliveredPets && (
            <TabsContent value="my-pet" data-testid="my-pet-passport-section">
              <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
                {deliveredRequests.map((request) => {
                  const pet = request.pet || {};
                  const records = medicalRecordsByPetId[request.pet_id] || [];
                  const firstVaccination = records.find((record) => record?.vaccination_date)?.vaccination_date;
                  return (
                    <Card key={`passport-${request.id}`} className="app-card glass-card rounded-2xl">
                      <CardHeader>
                        <div className="flex items-start justify-between">
                          <div>
                            <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>
                              {pet.name || "Your Pet"} • Digital Passport
                            </CardTitle>
                            <p className="text-sm text-slate-500">{pet.breed || "Breed unavailable"}</p>
                            <p className="text-sm text-slate-500">Official Owner: {user.name}</p>
                          </div>
                          <StatusBadge status={request.status || "delivered"} />
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-4">
                        <div className="rounded-xl border border-[#DBE4EE] bg-white p-4">
                          <h4 className="mb-3 text-sm font-semibold text-slate-800">Health Timeline</h4>
                          <div className="space-y-3 border-l-2 border-[#DBE4EE] pl-4">
                            <div>
                              <p className="text-xs font-semibold uppercase text-slate-500">Birth / Rescue Date</p>
                              <p className="text-sm text-slate-700">{pet.created_at ? new Date(pet.created_at).toLocaleDateString() : "Not available"}</p>
                            </div>
                            <div>
                              <p className="text-xs font-semibold uppercase text-slate-500">Vaccination 1</p>
                              <p className="text-sm text-slate-700">{firstVaccination || "Pending medical entry"}</p>
                            </div>
                            <div>
                              <p className="text-xs font-semibold uppercase text-slate-500">AI Health Check</p>
                              <p className="text-sm text-slate-700">{request.delivered_at ? new Date(request.delivered_at).toLocaleDateString() : "Pending handover"}</p>
                            </div>
                          </div>
                        </div>
                        <Button onClick={() => downloadCertificate(request)} className="bg-[#F59E0B] text-white hover:bg-[#D97706] rounded-xl">
                          <FileDown className="mr-2 h-4 w-4" />
                          Download Certificate
                        </Button>
                      </CardContent>
                    </Card>
                  );
                })}
              </motion.div>
            </TabsContent>
          )}

          {/* Browse Pets */}
          <TabsContent value="browse" data-testid="browse-pets-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
              {/* Filters */}
              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: 'Poppins, sans-serif' }}>Filter Pets</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex gap-4 flex-wrap">
                    <Input
                      data-testid="filter-breed-input"
                      placeholder="Breed"
                      value={filters.breed}
                      onChange={(e) => setFilters({ ...filters, breed: e.target.value })}
                      className="input-field max-w-xs"
                    />
                    <Input
                      data-testid="filter-age-input"
                      type="number"
                      placeholder="Max Age"
                      value={filters.age}
                      onChange={(e) => setFilters({ ...filters, age: e.target.value })}
                      className="input-field max-w-xs"
                    />
                    <Button
                      data-testid="ai-recommend-btn"
                      onClick={() => setShowAIDialog(true)}
                      className="bg-[#10B981] text-white hover:bg-[#059669] rounded-xl"
                    >
                      Get AI Recommendations
                    </Button>
                  </div>
                  {dogApiLoading && (
                    <p className="text-xs text-slate-500">Loading breed suggestions from Dog API...</p>
                  )}
                  {!String(filters.breed || "").trim() && (
                    <div className="flex flex-wrap gap-2">
                      {famousBreeds.map((breedName) => (
                        <button
                          key={breedName}
                          type="button"
                          onClick={() => setFilters({ ...filters, breed: breedName })}
                          className="rounded-full border border-[#DBE4EE] bg-[#F8FAFC] px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-[#EFF6FF]"
                        >
                          {breedName}
                        </button>
                      ))}
                    </div>
                  )}
                  {dogApiBreeds.length > 0 && (
                    <div className="flex flex-wrap gap-2">
                      {dogApiBreeds.map((breed) => (
                        <button
                          key={breed.id || breed.name}
                          type="button"
                          onClick={() => {
                            setFilters({ ...filters, breed: breed.name || "" });
                            setDogApiBreeds([]);
                          }}
                          className="rounded-full border border-[#DBE4EE] bg-white px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-[#EFF6FF]"
                        >
                          {breed.name}
                        </button>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Pet Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {petsLoading &&
                  Array.from({ length: 6 }).map((_, idx) => (
                    <div key={`pet-skeleton-${idx}`} className="rounded-2xl border border-[#DBE4EE] bg-white p-4 shadow-sm">
                      <div className="h-48 w-full rounded-xl bg-[#EFF6FF] animate-pulse" />
                      <div className="mt-4 h-5 w-1/2 rounded bg-[#EFF6FF] animate-pulse" />
                      <div className="mt-2 h-4 w-2/3 rounded bg-[#EFF6FF] animate-pulse" />
                      <div className="mt-4 h-10 w-full rounded-lg bg-[#EFF6FF] animate-pulse" />
                    </div>
                  ))}

                {!petsLoading && pets.map((pet) => (
                  <PetCard
                    key={pet.id}
                    pet={pet}
                    onApply={applyForAdoption}
                    applyLoading={applyingPetId === pet.id}
                    onPassport={fetchPassport}
                    onChat={openShelterChat}
                    onViewDetails={setSelectedPet}
                  />
                ))}
              </div>

              {!petsLoading && pets.length === 0 && (
                <Card className="app-card glass-card rounded-2xl text-center">
                  <CardContent className="py-12 flex flex-col items-center gap-3">
                    <div className="h-16 w-16 rounded-full bg-[#EFF6FF] flex items-center justify-center">
                      <SearchX className="w-8 h-8 text-[#F59E0B]" />
                    </div>
                    <h3 className="text-xl font-bold text-[#0F172A]" style={{ fontFamily: "Poppins, sans-serif" }}>No pets match your filters</h3>
                    <p className="text-sm text-[#64748B]">Try another breed/age filter, or get notified when a matching pet arrives.</p>
                    <Button
                      className="bg-[#F59E0B] text-white hover:bg-[#D97706] rounded-xl"
                      onClick={() => toast.success("You will be notified when matching pets are available.")}
                    >
                      Get Notified
                    </Button>
                  </CardContent>
                </Card>
              )}
            </motion.div>
          </TabsContent>

          {/* My Applications */}
          <TabsContent value="requests" data-testid="my-requests-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
              {myRequests.map(req => (
                <Card key={req.id} className="app-card glass-card rounded-2xl" data-testid={`request-card-${req.id}`}>
                  <CardHeader>
                    <div className="flex justify-between items-start">
                      <div>
                        <CardTitle style={{ fontFamily: 'Poppins, sans-serif' }}>{req.pet?.name || "Pet"}</CardTitle>
                        <p className="text-sm text-[#64748B]">{req.pet?.breed}</p>
                      </div>
                      <StatusBadge status={req.status} />
                    </div>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm text-[#0F172A]/80">Applied on: {new Date(req.created_at).toLocaleDateString()}</p>
                    {req.status === "approved" && (
                      <Button
                        size="sm"
                        onClick={() => payAdoptionFee(req.id)}
                        className="mt-3 mr-2 bg-[#F59E0B] text-white hover:bg-[#D97706] rounded-xl"
                        disabled={payingRequestId === req.id}
                      >
                        {payingRequestId === req.id ? "Processing..." : "Pay Adoption Fee"}
                      </Button>
                    )}
                    {(req.status === "payment_received" || req.status === "delivered") && (
                      <Button
                        size="sm"
                        onClick={() => setShowPickupQRFor(req.id)}
                        className="mt-3 mr-2 bg-[#3B82F6] text-white hover:bg-[#2563EB] rounded-xl"
                      >
                        <QrCode className="mr-2 h-4 w-4" />
                        View Pickup QR
                      </Button>
                    )}
                    {!String(req.status).startsWith("cancelled") && req.status !== "rejected" && (
                      <Button
                        size="sm"
                        variant="outline"
                        className="mt-3 border-[#DBE4EE] text-[#0F172A] hover:bg-[#EFF6FF] rounded-xl"
                        onClick={() => cancelAdoptionRequest(req.id)}
                      >
                        Cancel Request
                      </Button>
                    )}
                  </CardContent>
                </Card>
              ))}

              {myCheckIns.length > 0 && (
                <Card className="app-card glass-card rounded-2xl">
                  <CardHeader>
                    <CardTitle style={{ fontFamily: 'Poppins, sans-serif' }}>Post-Adoption Check-ins</CardTitle>
                    <CardDescription>Automated follow-ups scheduled after approvals</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {myCheckIns.map((checkin) => (
                      <div key={checkin.id} className="border border-[#DBE4EE] rounded-xl p-3 flex items-center justify-between">
                        <div>
                          <p className="text-sm font-medium text-[#0F172A]">
                            Day {checkin.day_offset} follow-up for {checkin.pet?.name || "your pet"}
                          </p>
                          <p className="text-xs text-[#64748B]">Due: {new Date(checkin.due_at).toLocaleString()}</p>
                          {checkin.ai_assessment && (
                            <p className="text-xs text-[#0F172A] mt-2 whitespace-pre-wrap">{checkin.ai_assessment}</p>
                          )}
                          {checkin.status !== "completed" && (
                            <Input
                              type="file"
                              accept="image/*"
                              className="mt-2 input-field max-w-xs"
                              onChange={(e) => setCheckInPhotos({ ...checkInPhotos, [checkin.id]: e.target.files?.[0] || null })}
                            />
                          )}
                        </div>
                        {checkin.status === "completed" ? (
                          <StatusBadge status={checkin.status} />
                        ) : (
                          <Button onClick={() => completeCheckIn(checkin.id)} size="sm" className="bg-[#10B981] hover:bg-[#059669] text-white rounded-xl">
                            <CheckCheck className="w-4 h-4 mr-1" />
                            Complete
                          </Button>
                        )}
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}
            </motion.div>
          </TabsContent>

          {/* Appointments */}
          <TabsContent value="appointments" data-testid="appointments-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
            <AppointmentModal vets={vets} onBookAppointment={bookAppointment} />
              {myAppointments.map(appt => (
                <Card key={appt.id} className="app-card glass-card rounded-2xl" data-testid={`appointment-card-${appt.id}`}>
                  <CardHeader>
                    <div className="flex justify-between items-start">
                      <div>
                        <CardTitle style={{ fontFamily: 'Poppins, sans-serif' }}>Dr. {appt.vet?.name || "Veterinarian"}</CardTitle>
                        <p className="text-sm text-[#64748B]">{appt.pet_name}</p>
                      </div>
                      <StatusBadge status={appt.status} />
                    </div>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm text-[#0F172A]/80">{appt.date} at {appt.time}</p>
                    {appt.reason && <p className="text-sm text-[#64748B] mt-2">{appt.reason}</p>}
                    {!["cancelled", "cancelled_by_admin", "completed"].includes(appt.status) && (
                      <Button
                        size="sm"
                        variant="outline"
                        className="mt-3 border-[#DBE4EE] text-[#0F172A] hover:bg-[#EFF6FF] rounded-xl"
                        onClick={() => cancelAppointment(appt.id)}
                      >
                        Cancel Appointment
                      </Button>
                    )}
                  </CardContent>
                </Card>
              ))}
            </motion.div>
          </TabsContent>

          <TabsContent value="billing" data-testid="billing-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Adoption Pricing</CardTitle>
                  <CardDescription>Select a plan, then pay from the approved application card.</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {PRICING.adopter.map((plan) => (
                    <div key={plan.plan_code} className="rounded-xl border border-[#DBE4EE] p-3 flex items-center justify-between gap-3">
                      <div>
                        <p className="font-semibold text-slate-900">{plan.label} - Rs {plan.amount_inr}</p>
                        <p className="text-xs text-slate-500">{plan.description}</p>
                      </div>
                      <Button
                        size="sm"
                        variant={selectedAdoptionPlan === plan.plan_code ? "default" : "outline"}
                        onClick={() => setSelectedAdoptionPlan(plan.plan_code)}
                        className={selectedAdoptionPlan === plan.plan_code ? "bg-[#10B981] text-white hover:bg-[#059669]" : "border-[#DBE4EE]"}
                      >
                        {selectedAdoptionPlan === plan.plan_code ? "Selected" : "Select"}
                      </Button>
                    </div>
                  ))}
                </CardContent>
              </Card>

              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Payment History</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {payments.length === 0 && <p className="text-sm text-slate-500">No payments yet.</p>}
                  {payments.slice(0, 10).map((item) => (
                    <div key={item.id} className="rounded-xl border border-[#DBE4EE] p-3 flex items-center justify-between">
                      <div>
                        <p className="text-sm font-semibold text-slate-900">{item.plan_code}</p>
                        <p className="text-xs text-slate-500">{new Date(item.created_at).toLocaleString()}</p>
                      </div>
                      <div className="text-right">
                        <p className="text-sm font-semibold text-slate-900">Rs {(Number(item.amount_paise || 0) / 100).toFixed(2)}</p>
                        <StatusBadge status={item.status} />
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </motion.div>
          </TabsContent>

          {/* Map View */}
          <TabsContent value="map" data-testid="map-view-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
            <div className="mb-3 flex items-center justify-between gap-3">
              <p className="text-sm text-[#64748B]">{nearbyStatus || "Search nearby vets and shelters around Mumbai."}</p>
              <Button
                onClick={handleSearchNearby}
                disabled={nearbyLoading}
                className="bg-[#0F172A] text-white hover:bg-[#0B1220] rounded-xl disabled:opacity-70"
              >
                {nearbyLoading ? "Searching..." : "Search Nearby"}
              </Button>
            </div>
            <Card className="app-card glass-card rounded-2xl overflow-hidden p-0">
              <MapView pets={pets} shelters={nearbyShelters} vets={nearbyVets} pois={nearbyPois} userCoords={userCoords} />
            </Card>
            </motion.div>
          </TabsContent>

          {/* AI Tools */}
          <TabsContent value="ai" data-testid="ai-tools-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
              <p className="text-xs text-slate-500">
                Powered by Groq LLaMA 3.3 70B for near real-time responses.
              </p>
              <Tabs value={activeAiTab} onValueChange={setActiveAiTab}>
                <TabsList className="bg-white border border-[#DBE4EE] rounded-xl p-1">
                  <TabsTrigger value="disease">Disease Predictor</TabsTrigger>
                  <TabsTrigger value="triage">Emergency Triage</TabsTrigger>
                  <TabsTrigger value="safe-home">Safe-Home Analyzer</TabsTrigger>
                </TabsList>

                <TabsContent value="disease">
                  <Card className="app-card glass-card rounded-2xl">
                    <CardHeader>
                      <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Medical Insight</CardTitle>
                      <CardDescription>Symptom tagging + probability gauge for quick clinical guidance</CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4">
                      <div className="grid grid-cols-3 gap-2">
                        {[1, 2, 3].map((step) => (
                          <div
                            key={step}
                            className={`rounded-lg px-2 py-2 text-center text-xs font-semibold ${
                              diseaseStep === step ? "bg-[#10B981] text-white" : "bg-[#EFF6FF] text-slate-600"
                            }`}
                          >
                            Step {step}
                          </div>
                        ))}
                      </div>

                      {diseaseStep === 1 && (
                        <div className="space-y-3">
                          <Input
                            data-testid="disease-breed-input"
                            placeholder="Breed"
                            value={diseaseInput.breed}
                            onChange={(e) => setDiseaseInput({ ...diseaseInput, breed: e.target.value })}
                            className="input-field"
                          />
                          <Input
                            data-testid="disease-age-input"
                            type="number"
                            placeholder="Pet Age"
                            value={diseaseInput.pet_age}
                            onChange={(e) => setDiseaseInput({ ...diseaseInput, pet_age: parseInt(e.target.value || "1", 10) })}
                            className="input-field"
                          />
                        </div>
                      )}

                      {diseaseStep === 2 && (
                        <div className="space-y-3">
                          <div className="flex flex-wrap gap-2">
                            {symptomTags.map((tag) => {
                              const selected = selectedSymptoms.some((item) => item.toLowerCase() === tag.toLowerCase());
                              return (
                                <button
                                  key={tag}
                                  type="button"
                                  onClick={() => toggleSymptomTag(tag)}
                                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                                    selected ? "bg-[#10B981] text-white" : "bg-[#EFF6FF] text-slate-700"
                                  }`}
                                >
                                  #{tag.replace(/\s+/g, "")}
                                </button>
                              );
                            })}
                          </div>
                          <Textarea
                            data-testid="disease-symptoms-input"
                            placeholder="Describe symptoms and recent changes in appetite/behavior..."
                            value={diseaseInput.symptoms}
                            onChange={(e) => setDiseaseInput({ ...diseaseInput, symptoms: e.target.value })}
                            className="input-field min-h-[110px]"
                          />
                        </div>
                      )}

                      {diseaseStep === 3 && (
                        <div className="space-y-3 rounded-xl border border-[#DBE4EE] bg-[#F8FAFC] p-4">
                          <div className="mx-auto h-40 w-40">
                            <Doughnut data={diseaseGaugeData} options={{ plugins: { legend: { display: false } } }} />
                          </div>
                          <p className="text-center text-sm font-semibold text-slate-700">
                            {diseasePrimaryLabel} • {diseaseConfidence}% guidance confidence
                          </p>
                          {healthGuidanceData?.summary || aiResult?.prediction ? (
                            <div className="space-y-3">
                              <p className="text-xs text-slate-700 whitespace-pre-wrap">
                                {healthGuidanceData?.summary || aiResult.prediction}
                              </p>
                              <div className="grid gap-2 sm:grid-cols-2">
                                <div className="rounded-lg bg-white p-3 text-xs text-slate-700 shadow-sm">
                                  <p className="font-semibold text-slate-900">Urgency</p>
                                  <p className="mt-1">
                                    {healthGuidanceData?.urgency_level || "unknown"}
                                    {typeof healthGuidanceData?.urgency_score === "number" ? ` (${healthGuidanceData.urgency_score}/100)` : ""}
                                  </p>
                                </div>
                                <div className="rounded-lg bg-white p-3 text-xs text-slate-700 shadow-sm">
                                  <p className="font-semibold text-slate-900">When to visit a vet</p>
                                  <p className="mt-1">{healthGuidanceData?.when_to_visit_vet || "If symptoms worsen or persist"}</p>
                                </div>
                              </div>
                              {Array.isArray(healthGuidanceData?.possible_concerns) && healthGuidanceData.possible_concerns.length > 0 && (
                                <div className="rounded-lg bg-white p-3 text-xs text-slate-700 shadow-sm">
                                  <p className="font-semibold text-slate-900">Possible concerns</p>
                                  <ul className="mt-2 list-disc pl-4">
                                    {healthGuidanceData.possible_concerns.slice(0, 4).map((item) => (
                                      <li key={item}>{item}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                              {Array.isArray(healthGuidanceData?.immediate_actions) && healthGuidanceData.immediate_actions.length > 0 && (
                                <div className="rounded-lg bg-white p-3 text-xs text-slate-700 shadow-sm">
                                  <p className="font-semibold text-slate-900">Immediate actions</p>
                                  <ul className="mt-2 list-disc pl-4">
                                    {healthGuidanceData.immediate_actions.slice(0, 4).map((item) => (
                                      <li key={item}>{item}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                              {healthGuidanceData?.disclaimer && (
                                <p className="rounded-lg bg-amber-50 p-2 text-[11px] font-medium text-amber-800">
                                  {healthGuidanceData.disclaimer}
                                </p>
                              )}
                            </div>
                          ) : (
                            <p className="text-xs text-slate-500">Run guidance to view safety-oriented pet care recommendations.</p>
                          )}
                          <p className="rounded-lg bg-red-50 p-2 text-xs font-bold text-red-700">
                            Guidance only, not a diagnosis. Please consult a professional vet immediately in emergencies.
                          </p>
                        </div>
                      )}

                      {diseaseLoading && (
                        <p className="text-sm text-slate-500">{thinkingMessages[diseaseThinkingIdx]}</p>
                      )}

                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          disabled={diseaseStep === 1}
                          onClick={() => setDiseaseStep((step) => Math.max(1, step - 1))}
                          className="flex-1 border-[#DBE4EE]"
                        >
                          Back
                        </Button>
                        {diseaseStep < 3 ? (
                          <Button
                            onClick={() => setDiseaseStep((step) => Math.min(3, step + 1))}
                            className="flex-1 bg-[#10B981] text-white hover:bg-[#059669]"
                          >
                            Next Step
                          </Button>
                        ) : (
                          <Button
                            data-testid="predict-disease-btn"
                            onClick={() => {
                              predictDisease();
        setShowDiseaseDialog(true);
                            }}
                            className="flex-1 bg-[#F59E0B] text-white hover:bg-[#D97706]"
                            disabled={diseaseLoading}
                          >
                            {diseaseLoading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Stethoscope className="mr-2 h-4 w-4" />}
                            {diseaseLoading ? "Analyzing..." : "Get Health Guidance"}
                          </Button>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                </TabsContent>

                <TabsContent value="triage">
                  <Card
                    className={`app-card rounded-2xl border ${
                      triageCategory === "EMERGENCY"
                        ? "border-red-300 bg-red-50 emergency-pulse"
                        : triageCategory === "URGENT"
                        ? "border-amber-300 bg-amber-50"
                        : "glass-card border-emerald-200 bg-emerald-50/60"
                    }`}
                  >
                    <CardHeader>
                      <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Traffic-Light Triage</CardTitle>
                      <CardDescription>
                        {triageCategory === "EMERGENCY"
                          ? "Critical status detected. Immediate care pathway activated."
                          : "Fast severity check with direct emergency bridge"}
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      <Textarea
                        placeholder="Symptoms and behavior"
                        value={triageInput.symptoms}
                        onChange={(e) => setTriageInput({ ...triageInput, symptoms: e.target.value })}
                        className="input-field"
                      />
                      <Input
                        type="number"
                        placeholder="Pet age"
                        value={triageInput.pet_age}
                        onChange={(e) => setTriageInput({ ...triageInput, pet_age: parseInt(e.target.value || "0", 10) })}
                        className="input-field"
                      />
                      <Input
                        placeholder="Breed"
                        value={triageInput.breed}
                        onChange={(e) => setTriageInput({ ...triageInput, breed: e.target.value })}
                        className="input-field"
                      />
                      {triageLoading && (
                        <p className="text-sm text-slate-500">{thinkingMessages[triageThinkingIdx]}</p>
                      )}
                      <Button onClick={runTriage} className="w-full bg-[#0F172A] text-white hover:bg-[#0B1220] rounded-xl" disabled={triageLoading}>
                        {triageLoading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <ShieldAlert className="w-4 h-4 mr-2" />}
                        {triageLoading ? "Analyzing..." : "Run Triage"}
                      </Button>

                      {triageCategory === "EMERGENCY" && emergencyHospitals.length > 0 && (
                        <div className="space-y-2 rounded-xl border border-red-200 bg-white/80 p-3">
                          <p className="text-sm font-bold text-red-700">
                            Emergency: closest 24/7 hospitals in Mumbai
                          </p>
                          {emergencyHospitals.map((hospital) => (
                            <div key={hospital.id} className="rounded-lg border border-[#DBE4EE] p-2">
                              <p className="text-sm font-semibold text-slate-800">{hospital.name}</p>
                              <p className="text-xs text-slate-500">{hospital.display_name || "Mumbai"}</p>
                              <div className="mt-2 flex gap-2">
                                <a href="tel:+919999900000" className="rounded-md bg-red-600 px-3 py-1 text-xs font-semibold text-white">
                                  Call Now
                                </a>
                                <a
                                  target="_blank"
                                  rel="noreferrer"
                                  href={`https://www.google.com/maps/search/?api=1&query=${hospital.coordinates.lat},${hospital.coordinates.lng}`}
                                  className="rounded-md bg-slate-800 px-3 py-1 text-xs font-semibold text-white"
                                >
                                  Navigate
                                </a>
                              </div>
                            </div>
                          ))}
                          <p className="text-xs text-slate-500">
                            Our Triage AI doesn't just diagnose; it creates a direct bridge to emergency care within seconds.
                          </p>
                        </div>
                      )}
                    </CardContent>
                  </Card>
                </TabsContent>

                <TabsContent value="safe-home">
                  <Card className="app-card glass-card rounded-2xl">
                    <CardHeader>
                      <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Safe-Home Analyzer</CardTitle>
                      <CardDescription>Multi-modal home inspection with structured safety scorecard</CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      <Input
                        placeholder="Pet type (dog/cat/etc.)"
                        value={safeHomeInput.pet_type}
                        onChange={(e) => setSafeHomeInput({ ...safeHomeInput, pet_type: e.target.value })}
                        className="input-field"
                      />
                      <Textarea
                        placeholder="Home description"
                        value={safeHomeInput.home_description}
                        onChange={(e) => setSafeHomeInput({ ...safeHomeInput, home_description: e.target.value })}
                        className="input-field"
                      />
                      <Textarea
                        placeholder="Video notes / observed hazards"
                        value={safeHomeInput.video_notes}
                        onChange={(e) => setSafeHomeInput({ ...safeHomeInput, video_notes: e.target.value })}
                        className="input-field"
                      />
                      <Input
                        placeholder="Rooms (comma separated)"
                        value={safeHomeInput.rooms}
                        onChange={(e) => setSafeHomeInput({ ...safeHomeInput, rooms: e.target.value })}
                        className="input-field"
                      />
                      <Input
                        type="file"
                        accept="video/*,image/*"
                        onChange={(e) => {
                          const file = e.target.files?.[0] || null;
                          setSafeHomeVideoFile(file);
                          if (safeHomePreviewUrl) {
                            URL.revokeObjectURL(safeHomePreviewUrl);
                          }
                          setSafeHomePreviewUrl(file ? URL.createObjectURL(file) : "");
                        }}
                        className="input-field"
                      />
                      {safeHomePreviewUrl && (
                        <div className="rounded-xl border border-[#DBE4EE] bg-white p-2">
                          {safeHomeVideoFile?.type?.startsWith("image/") ? (
                            <img src={safeHomePreviewUrl} alt="Home preview" className="h-44 w-full rounded-lg object-cover" />
                          ) : (
                            <video src={safeHomePreviewUrl} controls className="h-44 w-full rounded-lg object-cover" />
                          )}
                        </div>
                      )}
                      {safeHomeLoading && (
                        <p className="text-sm text-slate-500">{thinkingMessages[safeThinkingIdx]}</p>
                      )}
                      <Button onClick={runSafeHomeAnalysis} className="w-full bg-[#10B981] text-white hover:bg-[#059669] rounded-xl" disabled={safeHomeLoading}>
                        {safeHomeLoading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <House className="w-4 h-4 mr-2" />}
                        {safeHomeLoading ? "Analyzing..." : "Analyze Home"}
                      </Button>

                      {(homeSafetyScore !== null || homeHazards.length > 0) && (
                        <div className="space-y-2 rounded-xl border border-[#DBE4EE] bg-[#F8FAFC] p-4">
                          <p className="text-sm font-bold text-slate-800">Safety ScoreCard</p>
                          <p className="text-sm text-slate-700">Safety Score: {homeSafetyScore ?? "N/A"}/100</p>
                          <p className="text-sm text-slate-700">Suitability: {homeSuitability}</p>
                          <p className="text-sm text-slate-700">Hazards Detected: {homeHazards.length}</p>
                          {homeHazards.length > 0 && (
                            <ul className="list-disc pl-5 text-sm text-slate-600">
                              {homeHazards.map((hazard, idx) => (
                                <li key={`${hazard}-${idx}`}>{hazard}</li>
                              ))}
                            </ul>
                          )}
                          <div>
                            <p className="text-sm font-semibold text-slate-700">Action Items</p>
                            <ul className="list-disc pl-5 text-sm text-slate-600">
                              {homeActionItems.map((item, idx) => (
                                <li key={`${item}-${idx}`}>{item}</li>
                              ))}
                            </ul>
                          </div>
                          {homeApproved && <span className="status-pill status-pill-green">Final Approval Badge: Home Safe</span>}
                        </div>
                      )}
                    </CardContent>
                  </Card>
                </TabsContent>
              </Tabs>
            </motion.div>
          </TabsContent>
        </Tabs>
      </div>

      <AIDialogs
        showAIDialog={showAIDialog}
        setShowAIDialog={setShowAIDialog}
        showDiseaseDialog={showDiseaseDialog}
        setShowDiseaseDialog={setShowDiseaseDialog}
        showTriageDialog={showTriageDialog}
        setShowTriageDialog={setShowTriageDialog}
        showSafeHomeDialog={showSafeHomeDialog}
        setShowSafeHomeDialog={setShowSafeHomeDialog}
        showPassportDialog={showPassportDialog}
        setShowPassportDialog={setShowPassportDialog}
        aiContent={aiResult?.explanation || ""}
        diseaseContent={aiResult || ""}
        triageContent={triageResult}
        safeHomeContent={safeHomeResult}
        passportData={passportData}
        aiMatches={aiResult?.matches || []}
        recommendationForm={(
          <div className="space-y-4">
            <Input
              data-testid="ai-pref-breed-input"
              placeholder="Preferred Breed"
              onChange={(e) => setAiPrefs({ ...aiPrefs, preferred_breed: e.target.value })}
              className="input-field"
            />
            <Input
              data-testid="ai-pref-age-input"
              placeholder="Preferred Age"
              onChange={(e) => setAiPrefs({ ...aiPrefs, preferred_age: e.target.value })}
              className="input-field"
            />
            <Input
              placeholder="Home Type (apartment/house)"
              onChange={(e) => setAiPrefs({ ...aiPrefs, home_type: e.target.value })}
              className="input-field"
            />
            <Input
              placeholder="Hours away from home per day"
              type="number"
              onChange={(e) => setAiPrefs({ ...aiPrefs, away_hours_per_day: parseInt(e.target.value || "0", 10) })}
              className="input-field"
            />
            <Input
              placeholder="Activity Level (low/medium/high)"
              onChange={(e) => setAiPrefs({ ...aiPrefs, activity_level: e.target.value })}
              className="input-field"
            />
            <Input
              placeholder="Experience (first-time/intermediate/experienced)"
              onChange={(e) => setAiPrefs({ ...aiPrefs, experience_level: e.target.value })}
              className="input-field"
            />
            <Input
              placeholder="Kids at home? (yes/no)"
              onChange={(e) => setAiPrefs({ ...aiPrefs, has_kids: String(e.target.value).toLowerCase().startsWith("y") })}
              className="input-field"
            />
            <Button
              data-testid="submit-ai-prefs-btn"
              onClick={() => { getAIRecommendations(); setShowAIDialog(false); }}
              className="w-full bg-[#F59E0B] text-white hover:bg-[#D97706] rounded-xl"
            >
              Get Recommendations
            </Button>
          </div>
        )}
      />

      <PetDetailsModal
        open={!!selectedPet}
        onOpenChange={(open) => {
          if (!open) setSelectedPet(null);
        }}
        pet={selectedPet}
        secureProcessing={secureAdoptionProcessing}
        onSecureAdoption={runMockSecureAdoption}
      />

      {/* Chat Dialog */}
      <Dialog open={!!activeChat} onOpenChange={() => setActiveChat(null)}>
        <DialogContent className="max-w-2xl bg-white rounded-2xl p-0">
          {activeChat && (
            <Chat 
              API={API} 
              user={user} 
              room={activeChat.room} 
              roomName={activeChat.roomName} 
            />
          )}
        </DialogContent>
      </Dialog>

      <Dialog open={!!showPickupQRFor} onOpenChange={() => setShowPickupQRFor(null)}>
        <DialogContent className="max-w-md bg-white rounded-2xl">
          {showPickupQRFor ? <AdopterQR adoptionId={showPickupQRFor} /> : null}
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdopterDashboard;





