import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { Stethoscope, LogOut, Check, X, Plus, AlertTriangle, Clock3, HeartPulse } from "lucide-react";
import StatusBadge from "@/components/ui/StatusBadge";
import { PRICING, startPaymentFlow } from "@/lib/payments";
/* eslint-disable react-hooks/exhaustive-deps */

const VetDashboard = ({ API, user, onLogout }) => {
  const [appointments, setAppointments] = useState([]);
  const [medicalRecord, setMedicalRecord] = useState({ pet_id: "", diagnosis: "", prescription: "", vaccination_date: "", notes: "" });
  const [payments, setPayments] = useState([]);
  const [billing, setBilling] = useState({ lead_plan_active_until: null });
  const [payingLeadFeeFor, setPayingLeadFeeFor] = useState(null);

  // Intentionally run on mount only for dashboard bootstrap.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    fetchAppointments();
    fetchMyPayments();
  }, []);

  const fetchAppointments = async () => {
    const res = await axios.get(`${API}/vet/appointments`);
    setAppointments(res.data);
  };

  const fetchMyPayments = async () => {
    try {
      const res = await axios.get(`${API}/payments/my`);
      setPayments(res.data?.payments || []);
      setBilling(res.data?.billing || { lead_plan_active_until: null });
    } catch (error) {
      setPayments([]);
      setBilling({ lead_plan_active_until: null });
    }
  };

  const updateStatus = async (apptId, status) => {
    try {
      await axios.put(`${API}/appointments/${apptId}/status?new_status=${status}`);
      toast.success(`Appointment ${status}!`);
      fetchAppointments();
    } catch (error) {
      toast.error("Failed to update status");
    }
  };

  const cancelAppointment = async (apptId) => {
    try {
      await axios.put(`${API}/vet/appointments/${apptId}/cancel`);
      toast.success("Appointment cancelled");
      fetchAppointments();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to cancel appointment");
    }
  };

  const addMedicalRecord = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/medical-records`, medicalRecord);
      toast.success("Medical record added!");
      setMedicalRecord({ pet_id: "", diagnosis: "", prescription: "", vaccination_date: "", notes: "" });
    } catch (error) {
      toast.error("Failed to add record");
    }
  };

  const payLeadFee = async (appointmentId = null) => {
    try {
      setPayingLeadFeeFor(appointmentId || "global");
      const plan = PRICING.vet[0];
      await startPaymentFlow({
        API,
        planCode: plan.plan_code,
        entityId: appointmentId,
        user,
        title: "PetCare Vet Lead Fee",
        description: `Lead Generation Fee - Rs ${plan.amount_inr}`,
        onSuccess: async () => {
          toast.success("Lead visibility activated for 30 days");
          await fetchMyPayments();
        },
      });
    } catch (error) {
      toast.error(error?.response?.data?.detail || error?.message || "Payment failed");
    } finally {
      setPayingLeadFeeFor(null);
    }
  };

  const pendingCount = appointments.filter((a) => a.status === "pending").length;
  const confirmedCount = appointments.filter((a) => a.status === "confirmed").length;
  const urgentCount = appointments.filter((a) => {
    const text = `${a.reason || ""} ${a.status || ""}`.toLowerCase();
    return text.includes("urgent") || text.includes("emergency");
  }).length;

  return (
    <div className="app-container" data-testid="vet-dashboard">
      <header className="app-header sticky top-0 z-50">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4 sm:px-8 md:px-12">
          <div className="flex items-center gap-2">
            <Stethoscope className="h-8 w-8 text-[#10B981]" />
            <h1 className="text-2xl font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>Vet Portal</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-sm text-slate-500">Dr. {user.name}</span>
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
            { label: "Pending Visits", value: pendingCount, icon: Clock3, tone: "status-pill-yellow" },
            { label: "Confirmed Visits", value: confirmedCount, icon: HeartPulse, tone: "status-pill-green" },
            { label: "Urgent Alerts", value: urgentCount, icon: AlertTriangle, tone: "status-pill-red" },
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

        <Tabs defaultValue="appointments" className="space-y-6">
          <TabsList className="rounded-xl border border-[#DBE4EE] bg-white p-1">
            <TabsTrigger value="appointments" data-testid="tab-appointments">Appointments</TabsTrigger>
            <TabsTrigger value="records" data-testid="tab-medical-records">Medical Records</TabsTrigger>
            <TabsTrigger value="billing" data-testid="tab-billing">Billing</TabsTrigger>
          </TabsList>

          <TabsContent value="appointments" data-testid="appointments-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
              {appointments.map((appt) => (
                <Card key={appt.id} className="app-card glass-card rounded-2xl" data-testid={`vet-appointment-card-${appt.id}`}>
                  <CardHeader>
                    <div className="flex items-start justify-between">
                      <div>
                        <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>{appt.pet_name}</CardTitle>
                        <p className="text-sm text-slate-500">Owner: {appt.user?.name}</p>
                        <p className="text-sm text-slate-500">{appt.date} at {appt.time}</p>
                      </div>
                      <StatusBadge status={appt.status} />
                    </div>
                  </CardHeader>
                  <CardContent>
                    {appt.reason && <p className="mb-4 text-sm text-slate-600">Reason: {appt.reason}</p>}
                    {appt.status === "pending" && (
                      <div className="flex gap-2">
                        <Button data-testid={`confirm-appointment-btn-${appt.id}`} onClick={() => updateStatus(appt.id, "confirmed")} className="rounded-xl bg-[#10B981] text-white hover:bg-[#059669]">
                          <Check className="mr-2 h-4 w-4" />
                          Confirm
                        </Button>
                        <Button data-testid={`cancel-appointment-btn-${appt.id}`} onClick={() => updateStatus(appt.id, "cancelled")} variant="outline" className="rounded-xl border-[#DBE4EE] text-slate-700 hover:bg-slate-50">
                          <X className="mr-2 h-4 w-4" />
                          Cancel
                        </Button>
                        <Button
                          onClick={() => payLeadFee(appt.id)}
                          variant="outline"
                          className="rounded-xl border-[#DBE4EE] text-slate-700 hover:bg-slate-50"
                          disabled={payingLeadFeeFor === appt.id}
                        >
                          {payingLeadFeeFor === appt.id ? "Processing..." : "Pay Rs 99 Lead Fee"}
                        </Button>
                      </div>
                    )}
                    {appt.status === "confirmed" && (
                      <div className="flex gap-2">
                        <Button data-testid={`complete-appointment-btn-${appt.id}`} onClick={() => updateStatus(appt.id, "completed")} className="rounded-xl bg-[#10B981] text-white hover:bg-[#059669]">
                          Mark as Completed
                        </Button>
                        <Button onClick={() => cancelAppointment(appt.id)} variant="outline" className="rounded-xl border-[#DBE4EE] text-slate-700 hover:bg-slate-50">
                          Cancel
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>
              ))}
              {appointments.length === 0 ? (
                <Card className="app-card glass-card rounded-2xl">
                  <CardContent className="p-8 text-center">
                    <h3 className="text-lg font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>No appointments yet</h3>
                    <p className="mt-2 text-sm text-slate-500">New appointment requests will appear here.</p>
                  </CardContent>
                </Card>
              ) : null}
            </motion.div>
          </TabsContent>

          <TabsContent value="records" data-testid="medical-records-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Add Medical Record</CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={addMedicalRecord} className="space-y-4">
                    <Input data-testid="record-pet-id-input" placeholder="Pet ID (from appointments)" value={medicalRecord.pet_id} onChange={(e) => setMedicalRecord({ ...medicalRecord, pet_id: e.target.value })} required className="input-field" />
                    <Textarea data-testid="record-diagnosis-input" placeholder="Diagnosis" value={medicalRecord.diagnosis} onChange={(e) => setMedicalRecord({ ...medicalRecord, diagnosis: e.target.value })} required className="input-field" />
                    <Textarea data-testid="record-prescription-input" placeholder="Prescription" value={medicalRecord.prescription} onChange={(e) => setMedicalRecord({ ...medicalRecord, prescription: e.target.value })} className="input-field" />
                    <Input data-testid="record-vaccination-date-input" type="date" value={medicalRecord.vaccination_date} onChange={(e) => setMedicalRecord({ ...medicalRecord, vaccination_date: e.target.value })} className="input-field" />
                    <Textarea data-testid="record-notes-input" placeholder="Additional Notes" value={medicalRecord.notes} onChange={(e) => setMedicalRecord({ ...medicalRecord, notes: e.target.value })} className="input-field" />
                    <Button data-testid="submit-medical-record-btn" type="submit" className="w-full rounded-xl bg-[#F59E0B] text-white hover:bg-[#D97706]">
                      <Plus className="mr-2 h-4 w-4" />
                      Add Record
                    </Button>
                  </form>
                </CardContent>
              </Card>
            </motion.div>
          </TabsContent>

          <TabsContent value="billing" data-testid="billing-section">
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Lead Generation Plan</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="rounded-xl border border-[#DBE4EE] p-3 flex items-center justify-between">
                    <div>
                      <p className="font-semibold text-slate-900">Rs 99 per appointment lead</p>
                      <p className="text-xs text-slate-500">Visibility on nearby map for pet owners.</p>
                      {billing.lead_plan_active_until && (
                        <p className="text-xs text-slate-500">Active until: {new Date(billing.lead_plan_active_until).toLocaleString()}</p>
                      )}
                    </div>
                    <Button onClick={() => payLeadFee(null)} disabled={payingLeadFeeFor === "global"} className="rounded-xl bg-[#10B981] text-white hover:bg-[#059669]">
                      {payingLeadFeeFor === "global" ? "Processing..." : "Pay Now"}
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
        </Tabs>
      </div>
    </div>
  );
};

export default VetDashboard;
