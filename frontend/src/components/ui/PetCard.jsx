import { useState } from "react";
import { motion } from "framer-motion";
import { Loader2, MessageCircle, PawPrint, IdCard } from "lucide-react";
import { Button } from "@/components/ui/button";
import StatusBadge from "@/components/ui/StatusBadge";

const PetCard = ({ pet, onApply, onChat, onPassport, onViewDetails, applyLoading = false }) => {
  const [imageLoaded, setImageLoaded] = useState(false);
  const [imageError, setImageError] = useState(false);
  const adoptionFeeLabel = Number.isFinite(Number(pet?.adoption_fee_inr))
    ? `Rs ${Number(pet.adoption_fee_inr)}`
    : "Rs 499 - 999";

  return (
    <motion.div
      whileHover={{ y: -8, scale: 1.01 }}
      transition={{ duration: 0.2 }}
      className="group app-card glass-card rounded-2xl p-4"
      data-testid={`pet-card-${pet.id}`}
      onClick={() => onViewDetails?.(pet)}
    >
      <div className="relative h-48 overflow-hidden rounded-xl">
        {!imageLoaded && !imageError && <div className="absolute inset-0 animate-pulse bg-[#E2E8F0]" />}
        {pet.image && !imageError ? (
          <img
            src={pet.image}
            alt={pet.name}
            className="h-48 w-full object-cover transition-transform group-hover:scale-105"
            onLoad={() => setImageLoaded(true)}
            onError={() => {
              setImageLoaded(false);
              setImageError(true);
            }}
          />
        ) : (
          <div className="flex h-48 w-full items-center justify-center bg-[#EFF6FF]">
            <PawPrint className="h-16 w-16 text-[#3B82F6]/35" />
          </div>
        )}
        <div className="absolute right-2 top-2">
          <StatusBadge status={pet.adoption_status} />
        </div>
      </div>

      <div className="mt-4">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-xl font-bold text-slate-900">{pet.name}</h3>
          <span className="rounded-full bg-[#FEF3C7] px-3 py-1 text-xs font-semibold text-[#92400E]">
            Adoption Fee: {adoptionFeeLabel}
          </span>
        </div>
        <p className="text-sm text-slate-500">
          {pet.breed} • {pet.age} years • {pet.gender}
        </p>
        <p className="mt-2 line-clamp-2 text-sm text-slate-600">
          {pet.description || "A wonderful pet looking for a loving home."}
        </p>
        <div className="mt-4 flex gap-2">
          <Button
            onClick={(e) => {
              e.stopPropagation();
              onApply(pet.id);
            }}
            disabled={pet.adoption_status !== "available" || applyLoading}
            className="flex-1 rounded-lg bg-[#F59E0B] py-2 font-semibold text-white hover:bg-[#D97706]"
          >
            {applyLoading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : null}
            {applyLoading ? "Sending..." : "Apply to Adopt"}
          </Button>
          <Button
            size="icon"
            onClick={(e) => {
              e.stopPropagation();
              onChat(pet);
            }}
            className="h-10 w-10 rounded-xl bg-[#10B981] text-white hover:bg-[#059669]"
          >
            <MessageCircle className="h-5 w-5" />
          </Button>
          <Button
            size="icon"
            onClick={(e) => {
              e.stopPropagation();
              onPassport(pet.id);
            }}
            className="h-10 w-10 rounded-xl bg-[#3B82F6] text-white hover:bg-[#2563EB]"
          >
            <IdCard className="h-5 w-5" />
          </Button>
        </div>
      </div>
    </motion.div>
  );
};

export default PetCard;
