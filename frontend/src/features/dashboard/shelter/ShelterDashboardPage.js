import { useState, useEffect, useRef } from "react";
import { motion } from "framer-motion";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { PawPrint, LogOut, Plus, Check, X, MessageCircle, AlertTriangle, CheckCircle2, Clock3, QrCode } from "lucide-react";
import StatusBadge from "@/components/ui/StatusBadge";
import Chat from "@/components/Chat";
import ShelterScanner from "@/features/adoption/components/ShelterScanner";
import { buildChatRoomId } from "@/lib/chatRoom";
import { PRICING, startPaymentFlow } from "@/lib/payments";
/* eslint-disable react-hooks/exhaustive-deps */

const SleepingDogEmpty = () => (
  <div className="flex flex-col items-center gap-3 rounded-2xl border border-[#DBE4EE] bg-white/80 px-6 py-12 text-center">
    <svg width="118" height="84" viewBox="0 0 118 84" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <ellipse cx="58" cy="68" rx="42" ry="10" fill="#E2E8F0" />
      <circle cx="46" cy="40" r="18" fill="#F59E0B" />
      <circle cx="66" cy="40" r="16" fill="#FDBA74" />
      <circle cx="72" cy="37" r="2.5" fill="#334155" />
      <path d="M39 31L29 23L33 39" fill="#F59E0B" />
      <path d="M52 56C56 60 64 60 68 56" stroke="#334155" strokeWidth="2.8" strokeLinecap="round" />
      <path d="M84 26C89 22 96 24 99 29" stroke="#94A3B8" strokeWidth="3" strokeLinecap="round" />
      <path d="M90 20C93 18 97 19 99 22" stroke="#94A3B8" strokeWidth="3" strokeLinecap="round" />
    </svg>
    <h3 className="text-lg font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>
      All paws are currently in homes!
    </h3>
    <p className="text-sm text-slate-500">No pending adoption requests right now.</p>
  </div>
);

const ShelterDashboard = ({ API, user, onLogout }) => {
  const [myPets, setMyPets] = useState([]);
  const [requests, setRequests] = useState([]);
  const [newPet, setNewPet] = useState({ name: "", breed: "", age: 1, gender: "Male", health_status: "", description: "", image: "", imageFile: null });
  const [activeChat, setActiveChat] = useState(null);
  const [chatRooms, setChatRooms] = useState([]);
  const [handoverScanInputs, setHandoverScanInputs] = useState({});
  const [showScanner, setShowScanner] = useState(false);
  const [payments, setPayments] = useState([]);
  const [billing, setBilling] = useState({ billing_plan: "basic", billing_plan_active_until: null });
  const [payingPro, setPayingPro] = useState(false);
  const inboxTimerRef = useRef(null);

  // Intentionally run on mount only for dashboard bootstrap.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    fetchMyPets();
    fetchRequests();
    fetchChatRooms();
    fetchMyPayments();
    inboxTimerRef.current = setInterval(fetchChatRooms, 2000);
    return () => {
      if (inboxTimerRef.current) clearInterval(inboxTimerRef.current);
    };
  }, []);

  const fetchMyPets = async () => {
    const res = await axios.get(`${API}/shelter/pets`);
    setMyPets(res.data);
  };

  const fetchRequests = async () => {
    const res = await axios.get(`${API}/shelter/adoption-requests`);
    setRequests(res.data);
  };

  const fetchChatRooms = async () => {
    try {
      const res = await axios.get(`${API}/chat/rooms/my`, { params: { ts: Date.now() } });
      setChatRooms(res.data || []);
    } catch (error) {
      setChatRooms([]);
    }
  };

  const fetchMyPayments = async () => {
    try {
      const res = await axios.get(`${API}/payments/my`);
      setPayments(res.data?.payments || []);
      setBilling(res.data?.billing || { billing_plan: "basic", billing_plan_active_until: null });
    } catch (error) {
      setPayments([]);
      setBilling({ billing_plan: "basic", billing_plan_active_until: null });
    }
  };

  const addPet = async (e) => {
    e.preventDefault();
    try {
      const formData = new FormData();
      formData.append("name", newPet.name);
      formData.append("breed", newPet.breed);
      formData.append("age", newPet.age);
      formData.append("gender", newPet.gender);
      formData.append("health_status", newPet.health_status);
      formData.append("description", newPet.description);
      if (newPet.imageFile) {
        formData.append("image", newPet.imageFile);
      }

      await axios.post(`${API}/pets`, formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });

      toast.success("Pet added successfully!");
      fetchMyPets();
      setNewPet({ name: "", breed: "", age: 1, gender: "Male", health_status: "", description: "", image: "", imageFile: null });
    } catch (error) {
      toast.error("Failed to add pet");
    }
  };

  const updateRequestStatus = async (requestId, status) => {
    try {
      await axios.put(`${API}/adoption-requests/${requestId}/status?new_status=${status}`);
      toast.success(`Request ${status}!`);
      fetchRequests();
      fetchMyPets();
    } catch (error) {
      toast.error("Failed to update status");
    }
  };

  const cancelRequest = async (requestId) => {
    try {
      await axios.put(`${API}/shelter/adoption-requests/${requestId}/cancel`);
      toast.success("Request cancelled");
      fetchRequests();
      fetchMyPets();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to cancel request");
    }
  };

  const handleImageUpload = (e) => {
    const file = e.target.files[0];
    if (file) {
      setNewPet({ ...newPet, imageFile: file, image: URL.createObjectURL(file) });
    }
  };

  const confirmDelivery = async (req) => {
    try {
      const qrPayload = handoverScanInputs[req.id];
      if (!qrPayload) {
        toast.error("Paste scanned QR payload first");
        return;
      }
      await axios.post(`${API}/adoption/confirm-handover`, {
        adoption_id: req.id,
        qr_payload: qrPayload,
      });
      toast.success("Delivery confirmed");
      fetchRequests();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to confirm delivery");
    }
  };

  const buyShelterPro = async () => {
    try {
      setPayingPro(true);
      const plan = PRICING.shelter[0];
      await startPaymentFlow({
        API,
        planCode: plan.plan_code,
        user,
        title: "PetCare Shelter Pro",
        description: `Shelter Pro Monthly - Rs ${plan.amount_inr}`,
        onSuccess: async () => {
          toast.success("Shelter Pro activated");
          await fetchMyPayments();
        },
      });
    } catch (error) {
      toast.error(error?.response?.data?.detail || error?.message || "Payment failed");
    } finally {
      setPayingPro(false);
    }
  };

  const pendingCount = requests.filter((req) => req.status === "pending").length;
  const approvedCount = requests.filter((req) => req.status === "approved").length;
  const urgentCount = requests.filter((req) => String(req.status).toLowerCase().includes("urgent") || String(req.status).toLowerCase().includes("emergency")).length;
  const canChatForRequest = (status) =>
    !["rejected", "cancelled_by_adopter", "cancelled_by_shelter", "cancelled_by_admin", "delivered"].includes(status);

  return (
    <div className="app-container" data-testid="shelter-dashboard">
      <header className="app-header sticky top-0 z-50">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4 sm:px-8 md:px-12">
          <div className="flex items-center gap-2">
            <PawPrint className="h-8 w-8 text-[#10B981]" />
            <h1 className="text-2xl font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>Shelter Portal</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-sm text-slate-500">{user.shelter_name}</span>
            <Button data-testid="logout-btn" onClick={onLogout} variant="ghost" size="sm" className="rounded-xl text-slate-700 hover:bg-slate-100">
              <LogOut className="mr-2 h-4 w-4" />
              Logout
            </Button>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-6 py-8 sm:px-8 md:px-12">
        <div className="mb-6 grid grid-cols-1 gap-4 md:grid-cols-3">
          {[
            { label: "Pending Requests", value: pendingCount, icon: Clock3, tone: "status-pill-yellow" },
            { label: "Approved Today", value: approvedCount, icon: CheckCircle2, tone: "status-pill-green" },
            { label: "Urgent Cases", value: urgentCount, icon: AlertTriangle, tone: "status-pill-red" },
          ].map((item) => (
            <motion.div key={item.label} whileHover={{ y: -4 }} transition={{ duration: 0.2 }}>
              <Card className="app-card glass-card rounded-2xl">
                <CardContent className="flex items-center justify-between p-5">
                  <div>
                    <p className="text-sm text-slate-500">{item.label}</p>
                    <p className="text-3xl font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>{item.value}</p>
                  </div>
                  <div className={`status-pill ${item.tone}`}>
                    <item.icon className="h-4 w-4" />
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>

        <Tabs defaultValue="pets" className="space-y-6">
          <TabsList className="rounded-xl border border-[#DBE4EE] bg-white p-1">
            <TabsTrigger value="pets" data-testid="tab-my-pets">My Pets</TabsTrigger>
            <TabsTrigger value="requests" data-testid="tab-adoption-requests">Adoption Requests</TabsTrigger>
            <TabsTrigger value="inbox" data-testid="tab-chat-inbox">Inbox</TabsTrigger>
            <TabsTrigger value="billing" data-testid="tab-billing">Billing</TabsTrigger>
            <TabsTrigger value="add" data-testid="tab-add-pet">Add Pet</TabsTrigger>
          </TabsList>

          <TabsContent value="pets" data-testid="my-pets-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="grid grid-cols-1 gap-6 md:grid-cols-3">
              {myPets.map((pet) => (
                <motion.div key={pet.id} whileHover={{ y: -6 }} transition={{ duration: 0.2 }}>
                  <Card className="app-card glass-card overflow-hidden rounded-2xl" data-testid={`shelter-pet-card-${pet.id}`}>
                    {pet.image ? (
                      <img src={pet.image} alt={pet.name} className="h-48 w-full object-cover" />
                    ) : (
                      <div className="flex h-48 w-full items-center justify-center bg-[#EFF6FF]">
                        <PawPrint className="h-16 w-16 text-[#3B82F6]/30" />
                      </div>
                    )}
                    <CardHeader>
                      <div className="flex items-start justify-between">
                        <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>{pet.name}</CardTitle>
                        <StatusBadge status={pet.adoption_status} />
                      </div>
                      <p className="text-sm text-slate-500">{pet.breed} • {pet.age} years</p>
                    </CardHeader>
                  </Card>
                </motion.div>
              ))}
            </motion.div>
          </TabsContent>

          <TabsContent value="billing" data-testid="billing-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Plan & Pricing</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="rounded-xl border border-[#DBE4EE] p-3">
                    <p className="text-sm text-slate-600">Basic Plan: Rs 0 (up to 5 pets)</p>
                    <p className="text-sm text-slate-600">Current Plan: <span className="font-semibold text-slate-900">{billing.billing_plan || "basic"}</span></p>
                    {billing.billing_plan_active_until && (
                      <p className="text-xs text-slate-500">Active until: {new Date(billing.billing_plan_active_until).toLocaleString()}</p>
                    )}
                  </div>
                  <div className="rounded-xl border border-[#DBE4EE] p-3 flex items-center justify-between">
                    <div>
                      <p className="font-semibold text-slate-900">Shelter Pro - Rs 1499/month</p>
                      <p className="text-xs text-slate-500">Unlimited pets, AI home-safe analyzer, QR handover.</p>
                    </div>
                    <Button onClick={buyShelterPro} disabled={payingPro} className="bg-[#10B981] text-white hover:bg-[#059669] rounded-xl">
                      {payingPro ? "Processing..." : "Upgrade"}
                    </Button>
                  </div>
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

          <TabsContent value="inbox" data-testid="chat-inbox-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-3">
              {chatRooms.length === 0 && (
                <Card className="app-card glass-card rounded-2xl">
                  <CardContent className="py-6 text-sm text-slate-500">
                    No conversations yet.
                  </CardContent>
                </Card>
              )}
              {chatRooms.map((item) => (
                <Card key={item.room} className="app-card glass-card rounded-2xl">
                  <CardContent className="flex items-center justify-between p-4">
                    <div>
                      <p className="text-sm font-semibold text-slate-900">
                        {item.other_user?.name || item.other_user?.email || "Adopter"}
                      </p>
                      <p className="text-xs text-slate-500">
                        {item.last_message?.text || "No message preview"}
                      </p>
                    </div>
                    <Button
                      size="sm"
                      onClick={() => setActiveChat({ room: item.room, roomName: item.other_user?.name || "Adopter" })}
                      className="rounded-xl bg-[#3B82F6] text-white hover:bg-[#2563EB]"
                    >
                      Open Chat
                    </Button>
                  </CardContent>
                </Card>
              ))}
            </motion.div>
          </TabsContent>

          <TabsContent value="requests" data-testid="adoption-requests-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
              {requests.length === 0 ? <SleepingDogEmpty /> : null}
              {requests.map((req) => (
                <Card key={req.id} className="app-card glass-card rounded-2xl" data-testid={`adoption-request-card-${req.id}`}>
                  <CardHeader>
                    <div className="flex items-start justify-between">
                      <div>
                        <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>{req.pet?.name}</CardTitle>
                        <p className="text-sm text-slate-500">Applicant: {req.user?.name}</p>
                        <p className="text-sm text-slate-500">Email: {req.user?.email}</p>
                      </div>
                      <StatusBadge status={req.status} />
                    </div>
                  </CardHeader>
                  <CardContent>
                    {req.message && <p className="mb-4 text-sm text-slate-600">{req.message}</p>}
                    {req.status === "pending" && (
                      <div className="flex flex-wrap gap-2">
                        <Button data-testid={`approve-request-btn-${req.id}`} onClick={() => updateRequestStatus(req.id, "approved")} className="rounded-xl bg-[#10B981] text-white hover:bg-[#059669]">
                          <Check className="mr-2 h-4 w-4" />
                          Approve
                        </Button>
                        <Button data-testid={`reject-request-btn-${req.id}`} onClick={() => updateRequestStatus(req.id, "rejected")} variant="outline" className="rounded-xl border-[#DBE4EE] text-slate-700 hover:bg-slate-50">
                          <X className="mr-2 h-4 w-4" />
                          Reject
                        </Button>
                        {canChatForRequest(req.status) && (
                          <Button
                            size="icon"
                            onClick={() => setActiveChat({ room: buildChatRoomId(user.id || user.user_id, req.user_id), roomName: req.user?.name || "Applicant" })}
                            className="h-10 w-10 rounded-xl bg-[#3B82F6] text-white hover:bg-[#2563EB]"
                          >
                            <MessageCircle className="h-5 w-5" />
                          </Button>
                        )}
                      </div>
                    )}
                    {req.status !== "pending" && canChatForRequest(req.status) && (
                      <div className="mb-2">
                        <Button
                          size="icon"
                          onClick={() => setActiveChat({ room: buildChatRoomId(user.id || user.user_id, req.user_id), roomName: req.user?.name || "Applicant" })}
                          className="h-10 w-10 rounded-xl bg-[#3B82F6] text-white hover:bg-[#2563EB]"
                        >
                          <MessageCircle className="h-5 w-5" />
                        </Button>
                      </div>
                    )}
                    {!["rejected", "cancelled_by_adopter", "cancelled_by_shelter", "cancelled_by_admin"].includes(req.status) && req.status !== "pending" && (
                      <div className="mt-3 space-y-2">
                        <Button onClick={() => cancelRequest(req.id)} variant="outline" className="rounded-xl border-[#DBE4EE] text-slate-700 hover:bg-slate-50">
                          Cancel Request
                        </Button>
                        {req.status === "approved" && (
                          <>
                            <Button
                              onClick={() => setShowScanner(true)}
                              variant="outline"
                              className="rounded-xl border-[#DBE4EE] text-slate-700 hover:bg-slate-50"
                            >
                              <QrCode className="mr-2 h-4 w-4" />
                              Open QR Scanner
                            </Button>
                            <Textarea
                              placeholder="Paste scanned handover QR payload"
                              className="input-field"
                              value={handoverScanInputs[req.id] || ""}
                              onChange={(e) => setHandoverScanInputs({ ...handoverScanInputs, [req.id]: e.target.value })}
                            />
                            <Button onClick={() => confirmDelivery(req)} className="rounded-xl bg-[#F59E0B] text-white hover:bg-[#D97706]">
                              Confirm Delivery by QR
                            </Button>
                          </>
                        )}
                      </div>
                    )}
                  </CardContent>
                </Card>
              ))}
            </motion.div>
          </TabsContent>

          <TabsContent value="add" data-testid="add-pet-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Add New Pet</CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={addPet} className="space-y-4">
                    <Input data-testid="add-pet-name-input" placeholder="Pet Name" value={newPet.name} onChange={(e) => setNewPet({ ...newPet, name: e.target.value })} required className="input-field" />
                    <Input data-testid="add-pet-breed-input" placeholder="Breed" value={newPet.breed} onChange={(e) => setNewPet({ ...newPet, breed: e.target.value })} required className="input-field" />
                    <Input data-testid="add-pet-age-input" type="number" placeholder="Age" value={newPet.age} onChange={(e) => setNewPet({ ...newPet, age: parseInt(e.target.value || "1", 10) })} required className="input-field" />
                    <Select value={newPet.gender} onValueChange={(val) => setNewPet({ ...newPet, gender: val })}>
                      <SelectTrigger data-testid="add-pet-gender-select" className="input-field">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="Male">Male</SelectItem>
                        <SelectItem value="Female">Female</SelectItem>
                      </SelectContent>
                    </Select>
                    <Input data-testid="add-pet-health-input" placeholder="Health Status" value={newPet.health_status} onChange={(e) => setNewPet({ ...newPet, health_status: e.target.value })} required className="input-field" />
                    <Textarea data-testid="add-pet-description-input" placeholder="Description" value={newPet.description} onChange={(e) => setNewPet({ ...newPet, description: e.target.value })} className="input-field" />
                    <div>
                      <label className="mb-2 block text-sm font-medium text-slate-700">Pet Image</label>
                      <Input data-testid="add-pet-image-input" type="file" accept="image/*" onChange={handleImageUpload} className="input-field" />
                    </div>
                    <Button data-testid="submit-add-pet-btn" type="submit" className="w-full rounded-xl bg-[#F59E0B] text-white hover:bg-[#D97706]">
                      <Plus className="mr-2 h-4 w-4" />
                      Add Pet
                    </Button>
                  </form>
                </CardContent>
              </Card>
            </motion.div>
          </TabsContent>
        </Tabs>
      </div>

      <Dialog open={!!activeChat} onOpenChange={() => setActiveChat(null)}>
        <DialogContent className="max-w-2xl rounded-2xl bg-white p-0">
          {activeChat && <Chat API={API} user={user} room={activeChat.room} roomName={activeChat.roomName} />}
        </DialogContent>
      </Dialog>

      <Dialog open={showScanner} onOpenChange={setShowScanner}>
        <DialogContent className="max-w-xl rounded-2xl bg-white">
          <div className="space-y-3">
            <h3 className="text-lg font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>
              Scan Adopter Pickup QR
            </h3>
            <p className="text-sm text-slate-500">
              Scan the QR shown by adopter. Ownership and passport will transfer automatically.
            </p>
            <ShelterScanner
              API={API}
              onSuccess={(adoptionId) => {
                toast.success(`Handover confirmed for request ${adoptionId.slice(0, 8)}...`);
                setShowScanner(false);
                fetchRequests();
                fetchMyPets();
              }}
              onError={(message) => toast.error(message)}
            />
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default ShelterDashboard;


