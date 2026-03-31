import { Dialog, DialogContent } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import StatusBadge from "@/components/ui/StatusBadge";
import { ShieldCheck, Loader2 } from "lucide-react";

const buildAiBio = (pet) => {
  const temperament = pet?.temperament || "friendly and adaptable";
  const lifeSpan = pet?.life_span || "10-14 years";
  const group = pet?.breed_group || "companion";
  return `${pet?.name || "This pet"} is a ${group.toLowerCase()} profile pet with a ${temperament.toLowerCase()} temperament and an expected life span of ${lifeSpan}. Great fit for a stable, caring home.`;
};

const PetDetailsModal = ({ open, onOpenChange, pet, onSecureAdoption, secureProcessing = false }) => {
  if (!pet) return null;
  const fee = Number.isFinite(Number(pet?.adoption_fee_inr)) ? Number(pet.adoption_fee_inr) : 999;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl rounded-2xl bg-white p-0 overflow-hidden">
        <div className="grid grid-cols-1 md:grid-cols-2">
          <div className="h-72 md:h-full bg-[#EFF6FF]">
            {pet.image ? (
              <img src={pet.image} alt={pet.name} className="h-full w-full object-cover" />
            ) : null}
          </div>
          <div className="p-5 space-y-4">
            <div className="flex items-start justify-between gap-2">
              <h3 className="text-2xl font-bold text-slate-900">{pet.name}</h3>
              <StatusBadge status={pet.adoption_status} />
            </div>
            <p className="text-sm text-slate-600">
              {pet.breed} • {pet.age} years • {pet.gender}
            </p>
            <div className="rounded-xl border border-[#DBE4EE] bg-[#F8FAFC] p-3">
              <p className="text-xs font-semibold uppercase text-slate-500">Health Status</p>
              <p className="text-sm font-medium text-slate-800">{pet.health_status || "Healthy"}</p>
            </div>
            <div className="rounded-xl border border-[#DBE4EE] bg-[#EFF6FF] p-3">
              <p className="text-xs font-semibold uppercase text-slate-500">AI Bio</p>
              <p className="text-sm text-slate-700">{buildAiBio(pet)}</p>
            </div>
            <div className="rounded-xl border border-[#DBE4EE] bg-white p-3">
              <p className="text-xs font-semibold uppercase text-slate-500">Detailed Description</p>
              <p className="text-sm text-slate-700">{pet.description || "No additional description available."}</p>
            </div>
            <Button
              onClick={() => onSecureAdoption?.(pet)}
              disabled={secureProcessing || pet.adoption_status !== "available"}
              className="w-full rounded-xl bg-[#F59E0B] text-white hover:bg-[#D97706]"
            >
              {secureProcessing ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <ShieldCheck className="mr-2 h-4 w-4" />}
              {secureProcessing ? "Processing Payment..." : `Secure Adoption • Rs ${fee}`}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default PetDetailsModal;

