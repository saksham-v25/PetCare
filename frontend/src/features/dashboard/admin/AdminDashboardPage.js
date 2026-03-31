import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { Users, LogOut, Check, X, PawPrint, Heart, Calendar, TrendingUp } from "lucide-react";
import StatusBadge from "@/components/ui/StatusBadge";
/* eslint-disable react-hooks/exhaustive-deps */

/**
 * AdminDashboard Component
 * Handles user approvals and platform analytics.
 */
const AdminDashboard = ({ API, user, onLogout }) => {
  const [pendingUsers, setPendingUsers] = useState([]);
  const [analytics, setAnalytics] = useState({});
  const [allRequests, setAllRequests] = useState([]);
  const [allAppointments, setAllAppointments] = useState([]);
  const [paymentsSummary, setPaymentsSummary] = useState({ donation_tracker: [], by_role_inr: {}, total_revenue_inr: 0 });

  // Intentionally run on mount only for dashboard bootstrap.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    fetchPendingUsers();
    fetchAnalytics();
    fetchAllRequests();
    fetchAllAppointments();
    fetchPaymentsSummary();
  }, []);

  const fetchPendingUsers = async () => {
    const res = await axios.get(`${API}/admin/pending-users`);
    setPendingUsers(res.data);
  };

  const fetchAnalytics = async () => {
    const res = await axios.get(`${API}/admin/analytics`);
    setAnalytics(res.data);
  };

  const fetchAllRequests = async () => {
    const res = await axios.get(`${API}/admin/adoption-requests`);
    setAllRequests(res.data);
  };

  const fetchAllAppointments = async () => {
    const res = await axios.get(`${API}/admin/appointments`);
    setAllAppointments(res.data);
  };

  const fetchPaymentsSummary = async () => {
    try {
      const res = await axios.get(`${API}/admin/payments/summary`);
      setPaymentsSummary(res.data || { donation_tracker: [], by_role_inr: {}, total_revenue_inr: 0 });
    } catch (error) {
      setPaymentsSummary({ donation_tracker: [], by_role_inr: {}, total_revenue_inr: 0 });
    }
  };

  const approveUser = async (userId) => {
    try {
      await axios.post(`${API}/admin/approve-user/${userId}`);
      toast.success("User approved!");
      fetchPendingUsers();
      fetchAnalytics();
    } catch (error) {
      toast.error("Failed to approve user");
    }
  };

  const deleteUser = async (userId) => {
    try {
      await axios.delete(`${API}/admin/delete-user/${userId}`);
      toast.success("User deleted!");
      fetchPendingUsers();
      fetchAnalytics();
    } catch (error) {
      toast.error("Failed to delete user");
    }
  };

  const cancelRequest = async (requestId) => {
    try {
      await axios.put(`${API}/admin/adoption-requests/${requestId}/cancel`);
      toast.success("Request cancelled");
      fetchAllRequests();
      fetchAnalytics();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to cancel request");
    }
  };

  const cancelAppointment = async (appointmentId) => {
    try {
      await axios.put(`${API}/admin/appointments/${appointmentId}/cancel`);
      toast.success("Appointment cancelled");
      fetchAllAppointments();
      fetchAnalytics();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to cancel appointment");
    }
  };

  return (
    <div className="app-container" data-testid="admin-dashboard">
      <header className="app-header sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 sm:px-8 md:px-12 py-4 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <Users className="w-8 h-8 text-[#10B981]" />
            <h1 className="text-2xl font-bold text-slate-900" style={{ fontFamily: "Poppins, sans-serif" }}>Admin Portal</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-sm text-slate-500">{user.name}</span>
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

      <div className="max-w-7xl mx-auto px-6 sm:px-8 md:px-12 py-8">
        <Tabs defaultValue="analytics" className="space-y-6">
          <TabsList className="bg-white border border-[#DBE4EE] rounded-xl p-1">
            <TabsTrigger value="analytics" data-testid="tab-analytics">Analytics</TabsTrigger>
            <TabsTrigger value="pending" data-testid="tab-pending-users">Pending Approvals</TabsTrigger>
            <TabsTrigger value="cancellations" data-testid="tab-cancellations">Cancellations</TabsTrigger>
          </TabsList>

          <TabsContent value="analytics" data-testid="analytics-section">
            <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-6">
                {[
                  { label: "Total Users", value: analytics.total_users, icon: Users },
                  { label: "Total Pets", value: analytics.total_pets, icon: PawPrint },
                  { label: "Adoptions", value: analytics.total_adoptions, icon: Heart },
                  { label: "Appointments", value: analytics.total_appointments, icon: Calendar },
                  { label: "Pending Approvals", value: analytics.pending_approvals, icon: TrendingUp },
                  { label: "Payments This Month", value: analytics.payments_this_month, icon: TrendingUp },
                  { label: "Revenue (INR)", value: analytics.monthly_revenue_inr, icon: Heart }
                ].map((stat, i) => (
                <motion.div key={i} whileHover={{ y: -6 }} transition={{ duration: 0.2 }}>
                <Card className="app-card glass-card rounded-2xl" data-testid={`stat-card-${i}`}>
                  <CardHeader>
                    <stat.icon className="w-8 h-8 text-[#10B981] mb-2" />
                    <CardTitle className="text-3xl font-bold" style={{ fontFamily: "Poppins, sans-serif" }}>{stat.value || 0}</CardTitle>
                    <p className="text-sm text-slate-500">{stat.label}</p>
                  </CardHeader>
                </Card>
                </motion.div>
              ))}
            </div>
            <div className="mt-6 grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Donation Tracker</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {paymentsSummary.donation_tracker?.length ? paymentsSummary.donation_tracker.map((item) => (
                    <div key={item.shelter_name} className="rounded-xl border border-[#DBE4EE] p-3 flex items-center justify-between">
                      <p className="text-sm font-medium text-slate-900">{item.shelter_name}</p>
                      <p className="text-sm font-semibold text-[#10B981]">Rs {Number(item.amount_inr || 0).toFixed(2)}</p>
                    </div>
                  )) : <p className="text-sm text-slate-500">No shelter allocations recorded this month.</p>}
                </CardContent>
              </Card>

              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Revenue Split</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  <p className="text-sm font-semibold text-slate-900">Total: Rs {Number(paymentsSummary.total_revenue_inr || 0).toFixed(2)}</p>
                  {Object.entries(paymentsSummary.by_role_inr || {}).map(([role, amount]) => (
                    <div key={role} className="rounded-xl border border-[#DBE4EE] p-3 flex items-center justify-between">
                      <p className="text-sm text-slate-700 capitalize">{role}</p>
                      <p className="text-sm font-semibold text-slate-900">Rs {Number(amount || 0).toFixed(2)}</p>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          <TabsContent value="pending" data-testid="pending-users-section">
            <div className="space-y-4">
              {pendingUsers.map(u => (
                <Card key={u.id} className="app-card glass-card rounded-2xl" data-testid={`pending-user-card-${u.id}`}>
                  <CardHeader>
                    <div className="flex justify-between items-start">
                      <div>
                        <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>{u.name}</CardTitle>
                        <p className="text-sm text-slate-500">{u.email}</p>
                        <Badge className="mt-2 bg-[#EFF6FF] text-[#1E3A8A] px-3 py-1 rounded-full text-xs font-semibold uppercase">{u.role}</Badge>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent>
                    {u.shelter_name && <p className="text-sm text-slate-600">Shelter: {u.shelter_name}</p>}
                    {u.specialization && <p className="text-sm text-slate-600">Specialization: {u.specialization}</p>}
                    <div className="flex gap-2 mt-4">
                      <Button
                        data-testid={`approve-user-btn-${u.id}`}
                        onClick={() => approveUser(u.id)}
                        className="bg-[#10B981] text-white hover:bg-[#059669] rounded-xl"
                      >
                        <Check className="w-4 h-4 mr-2" />
                        Approve
                      </Button>
                      <Button
                        data-testid={`delete-user-btn-${u.id}`}
                        onClick={() => deleteUser(u.id)}
                        variant="outline"
                        className="border-[#DBE4EE] text-slate-700 hover:bg-slate-50 rounded-xl"
                      >
                        <X className="w-4 h-4 mr-2" />
                        Reject
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </TabsContent>

          <TabsContent value="cancellations" data-testid="cancellations-section">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Adoption Requests</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {allRequests.slice(0, 12).map((req) => (
                    <div key={req.id} className="border border-[#DBE4EE] rounded-xl p-3 flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-slate-800">Request #{req.id.slice(0, 8)}</p>
                        <div className="mt-1"><StatusBadge status={req.status} /></div>
                      </div>
                      {!String(req.status).startsWith("cancelled") && req.status !== "rejected" && (
                        <Button size="sm" variant="outline" className="rounded-xl border-[#DBE4EE]" onClick={() => cancelRequest(req.id)}>
                          Cancel
                        </Button>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>

              <Card className="app-card glass-card rounded-2xl">
                <CardHeader>
                  <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Appointments</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {allAppointments.slice(0, 12).map((appt) => (
                    <div key={appt.id} className="border border-[#DBE4EE] rounded-xl p-3 flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-slate-800">{appt.pet_name}</p>
                        <div className="mt-1"><StatusBadge status={appt.status} /></div>
                      </div>
                      {!["cancelled", "cancelled_by_admin", "completed"].includes(appt.status) && (
                        <Button size="sm" variant="outline" className="rounded-xl border-[#DBE4EE]" onClick={() => cancelAppointment(appt.id)}>
                          Cancel
                        </Button>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

export default AdminDashboard;
