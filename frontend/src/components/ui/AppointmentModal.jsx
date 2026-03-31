import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Calendar } from "lucide-react";
import { motion } from "framer-motion";

const AppointmentModal = ({ vets, onBookAppointment }) => {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.2 }}>
    <Card className="app-card glass-card rounded-2xl mb-6">
      <CardHeader>
        <CardTitle style={{ fontFamily: "Poppins, sans-serif" }}>Book Appointment</CardTitle>
      </CardHeader>
      <CardContent>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            onBookAppointment({
              vet_id: formData.get("vet_id"),
              pet_name: formData.get("pet_name"),
              date: formData.get("date"),
              time: formData.get("time"),
              reason: formData.get("reason"),
            });
            e.target.reset();
          }}
          className="space-y-4"
        >
          <Select name="vet_id" required>
            <SelectTrigger className="input-field">
              <SelectValue placeholder="Select Veterinarian" />
            </SelectTrigger>
            <SelectContent>
              {vets.map((vet) => (
                <SelectItem key={vet.id} value={vet.id}>{vet.name} - {vet.specialization}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Input name="pet_name" placeholder="Pet Name" required className="input-field" />
          <Input name="date" type="date" required className="input-field" />
          <Input name="time" type="time" required className="input-field" />
          <Textarea name="reason" placeholder="Reason for visit" className="input-field" />
          <Button type="submit" className="bg-[#F59E0B] text-white hover:bg-[#D97706] rounded-xl">
            <Calendar className="w-4 h-4 mr-2" />
            Book Appointment
          </Button>
        </form>
      </CardContent>
    </Card>
    </motion.div>
  );
};

export default AppointmentModal;
