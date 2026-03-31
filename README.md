# PetCare Connect: AI-Powered Pet Care & Adoption Platform

PetCare Connect is a comprehensive, full-stack application designed to revolutionize pet adoption and healthcare. By leveraging advanced AI models (Llama 3 via Groq), the platform provides personalized pet matching and preliminary veterinary diagnostics, alongside robust management tools for shelters and vets.

## 🌟 Key Features

### 🤖 AI-Driven Intelligence
- **AI Pet Recommender**: Smart matching of pets to potential adopters based on lifestyle, living conditions, and preferences.
- **Disease Predictor**: Symptom-based preliminary health analysis using LLMs to guide pet owners on when to seek professional care.

### 🏠 Adoption Management (Shelters & Adopters)
- **Pet Profiles**: Comprehensive listings including breed, age, health status, and images.
- **Application Tracking**: Seamless workflow for submitting and approving adoption requests.
- **Shelter Dashboard**: Centralized management for pet availability and application review.

### 🩺 Veterinary Services
- **Appointment Scheduling**: Real-time booking between adopters and verified veterinarians.
- **Electronic Medical Records (EMR)**: Secure storage and retrieval of pet health history, diagnoses, and prescriptions.
- **Vet Verification**: Admin-controlled approval process to ensure platform quality.

### 📊 Admin Analytics
- Global platform monitoring, user verification, and demographic insights.

---

## 🛠️ Technology Stack

### Frontend
- **Framework**: React.js (via CRA & Craco)
- **Styling**: Tailwind CSS, Radix UI (Glassmorphism design)
- **Icons**: Lucide React
- **State/Routing**: React Router, Custom Hooks
- **HTTP Client**: Axios

### Backend
- **Framework**: FastAPI (Python)
- **Database**: MongoDB (Async Motor driver)
- **Authentication**: JWT (JSON Web Tokens) with Bcrypt hashing
- **AI Integration**: Groq API (Llama 3.3 70B)
- **Validation**: Pydantic v2

---

## 🚀 Quick Start

### 1. Prerequisites
- **Node.js**: v18.0.0 or higher
- **Python**: v3.10.0 or higher
- **MongoDB**: A running instance (local or Atlas)

### 2. Backend Setup
```bash
# Navigate to the backend directory
cd backend

# Create a virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
# Create a .env file in the /backend folder:
MONGO_URL="your_mongodb_connection_string"
DB_NAME="pet_care_db"
JWT_SECRET="your_secure_secret"
JWT_ALGORITHM="HS256"
GROQ_API_KEY="your_groq_api_key"
CORS_ORIGINS="*"
LOCATIONIQ_API_KEY="your_locationiq_key"
RAZORPAY_KEY_ID="rzp_test_xxxxx"
RAZORPAY_KEY_SECRET="your_razorpay_secret"
DOG_API_KEY="your_dog_api_key"
```

**Run the backend:**
```bash
python -m uvicorn app.main:app --reload
```
The API will be available at `http://localhost:8000`.

**Import 50 dogs from Stanford Dogs dataset (Kaggle):**
```bash
# Extract dataset locally first (it must contain Images/)
cd backend
python import_stanford_dogs.py --dataset-root "C:\path\to\stanford-dogs-dataset" --limit 50 --shelter-email "shelter2@petcare.com"
```

### 3. Frontend Setup
```bash
# Navigate to the frontend directory
cd frontend

# Install dependencies
yarn install  # or npm install

# Configure environment variables
# Create a .env file in the /frontend folder:
REACT_APP_BACKEND_URL="http://localhost:8000"
REACT_APP_DOG_API_KEY="your_dog_api_key"  # optional, only for direct browser calls
```

**Run the frontend:**
```bash
yarn start
```
The application will launch at `http://localhost:3000`.

For LocationIQ map tiles in Leaflet, add this in `frontend/.env`:
```bash
REACT_APP_LOCATIONIQ_KEY="your_locationiq_key"
```

### Dog API Integration
- Backend secure proxy endpoints:
  - `GET /api/dog-api/breeds?limit=10&page=0&q=husky`
  - `GET /api/dog-api/breeds/{breed_id}`
  - `GET /api/dog-api/images/{image_id}`
- DB population endpoint:
  - `POST /api/dog-api/import-breeds` (admin/shelter)
- Script for importing ~30 dogs with breed traits and image URLs:
```bash
cd backend
python import_dog_api_breeds.py --limit 30 --shelter-email "shelter2@petcare.com"
```

## Pricing & Payments
- `Adopter`: one-time adoption fee (`₹499 / ₹799 / ₹999`) before QR pickup handover.
- `Shelter`: `Basic (free)` supports up to 5 pets, `Pro (₹1499/month)` unlocks unlimited pets + QR handover.
- `Vet`: `₹99` lead generation fee to activate map visibility for nearby adopters.
- `Admin`: dashboard includes monthly revenue split and donation tracker by shelter.

---

## 📁 Project Structure

```text
pet-care/
├── backend/            # FastAPI Project
│   ├── server.py       # Main API entry point
│   └── requirements.txt# Python dependencies
├── frontend/           # React Project
│   ├── src/
│   │   ├── components/ # UI Components (Radix/Tailwind)
│   │   ├── hooks/      # Custom React hooks
│   │   └── App.js      # Main App logic & Routing
│   └── package.json    # Frontend dependencies
├── tests/              # Automated test suites
└── README.md           # Project documentation
```

---

## 🛡️ License
Distributed under the MIT License. See `LICENSE` for more information.
