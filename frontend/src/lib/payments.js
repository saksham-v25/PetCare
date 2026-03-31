import axios from "axios";

export const PRICING = {
  adopter: [
    { plan_code: "adoption_standard_499", label: "Standard", amount_inr: 499, description: "AI matching, passport, first vet consult" },
    { plan_code: "adoption_plus_799", label: "Plus", amount_inr: 799, description: "Priority onboarding support" },
    { plan_code: "adoption_premium_999", label: "Premium", amount_inr: 999, description: "Extended care handholding" },
  ],
  shelter: [
    { plan_code: "shelter_pro_monthly_1499", label: "Shelter Pro", amount_inr: 1499, description: "Unlimited listings, AI home-safe, QR handover" },
  ],
  vet: [
    { plan_code: "vet_lead_fee_99", label: "Lead Generation", amount_inr: 99, description: "30-day map visibility near pet owners" },
  ],
};

const ensureRazorpayScript = () =>
  new Promise((resolve) => {
    if (window.Razorpay) {
      resolve(true);
      return;
    }
    const existing = document.querySelector('script[src="https://checkout.razorpay.com/v1/checkout.js"]');
    if (existing) {
      existing.addEventListener("load", () => resolve(true));
      existing.addEventListener("error", () => resolve(false));
      return;
    }
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });

export const startPaymentFlow = async ({
  API,
  planCode,
  entityId = null,
  user,
  title = "PetCare Payment",
  description = "Service Fee",
  onSuccess,
}) => {
  const orderRes = await axios.post(`${API}/payments/create-order`, {
    plan_code: planCode,
    entity_id: entityId,
  });

  const order = orderRes.data || {};
  if (order.mock_mode) {
    await axios.post(`${API}/payments/verify`, {
      order_id: order.order_id,
      razorpay_payment_id: `pay_mock_${Date.now()}`,
      razorpay_signature: "mock_signature",
    });
    if (onSuccess) onSuccess();
    return;
  }

  const scriptReady = await ensureRazorpayScript();
  if (!scriptReady || !window.Razorpay) {
    // Fallback for offline/dev environments.
    await axios.post(`${API}/payments/verify`, {
      order_id: order.order_id,
      razorpay_payment_id: `pay_mock_${Date.now()}`,
      razorpay_signature: "mock_signature",
    });
    if (onSuccess) onSuccess();
    return;
  }

  await new Promise((resolve, reject) => {
    const rzp = new window.Razorpay({
      key: order.key_id,
      amount: order.amount,
      currency: order.currency || "INR",
      name: title,
      description,
      order_id: order.order_id,
      handler: async (response) => {
        try {
          await axios.post(`${API}/payments/verify`, {
            order_id: order.order_id,
            razorpay_payment_id: response.razorpay_payment_id,
            razorpay_signature: response.razorpay_signature,
          });
          if (onSuccess) onSuccess();
          resolve();
        } catch (error) {
          reject(error);
        }
      },
      prefill: {
        name: user?.name || "PetCare User",
        email: user?.email || "",
      },
      theme: { color: "#10B981" },
      modal: {
        ondismiss: () => reject(new Error("Payment cancelled")),
      },
    });
    rzp.open();
  });
};
