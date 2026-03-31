import { Link } from "react-router-dom";

const PublicFooter = () => {
  return (
    <footer className="mt-16 border-t border-slate-200 bg-white">
      <div className="mx-auto grid w-full max-w-7xl gap-8 px-4 py-10 text-sm text-slate-600 sm:grid-cols-3 sm:px-6">
        <div>
          <p className="text-base font-bold text-slate-900">PetCare AI</p>
          <p className="mt-2">Smart adoption, verified shelters, and responsible veterinary care in one platform.</p>
        </div>
        <div>
          <p className="font-semibold text-slate-900">Product</p>
          <div className="mt-2 space-y-2">
            <Link to="/pets" className="block hover:text-sky-600">Browse Pets</Link>
            <Link to="/vets" className="block hover:text-sky-600">Find Vets</Link>
            <Link to="/match" className="block hover:text-sky-600">Smart Match Quiz</Link>
          </div>
        </div>
        <div>
          <p className="font-semibold text-slate-900">Company</p>
          <div className="mt-2 space-y-2">
            <Link to="/about" className="block hover:text-sky-600">About</Link>
            <Link to="/contact" className="block hover:text-sky-600">Contact</Link>
            <Link to="/faq" className="block hover:text-sky-600">FAQ</Link>
          </div>
        </div>
      </div>
      <div className="border-t border-slate-200 py-4 text-center text-xs text-slate-500">© {new Date().getFullYear()} PetCare AI. Built for safe adoption journeys.</div>
    </footer>
  );
};

export default PublicFooter;

