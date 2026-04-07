# 💰 SmartSpend - AI-Powered Financial Management

Full-stack financial management application with AI-powered receipt OCR, expense tracking, budget management, anomaly detection, and financial coaching.

## ✨ Features

- 🔐 **Secure Authentication** - Session-based user authentication
- 📸 **Receipt OCR** - Automatic receipt scanning with EasyOCR
- 💰 **Expense Tracking** - Comprehensive expense management
- 📊 **Budget Management** - Category-based budget tracking
- 🚨 **Anomaly Detection** - AI-powered unusual spending alerts
- 📈 **Analytics Dashboard** - Visual spending insights with charts
- 🤖 **AI Chatbot** - Financial advice powered by Groq/Llama
- 💯 **Health Score** - Financial wellness tracking
- 📅 **Recurring Expenses** - Automatic pattern detection
- 📤 **Export** - PDF reports and CSV exports

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- Node.js 22+
- PostgreSQL 16+
- PowerShell (Windows)

### Setup & Run

1. **Verify Setup**
```powershell
.\verify-setup.ps1
```

2. **Start Backend** (Terminal 1)
```powershell
.\start-backend.ps1
```

3. **Start Frontend** (Terminal 2)
```powershell
.\start-frontend.ps1
```

4. **Access Application**
- Frontend: http://localhost:5173
- API Docs: http://127.0.0.1:8000/docs

See [QUICK_START.md](QUICK_START.md) for detailed instructions.

## 🛠️ Technology Stack

### Backend
- **Framework**: FastAPI
- **Database**: PostgreSQL 16
- **ORM**: SQLAlchemy
- **Authentication**: Session-based with bcrypt
- **OCR**: EasyOCR
- **AI/LLM**: Groq API (Llama 3.1 70B)
- **Testing**: Pytest with Hypothesis

### Frontend
- **Framework**: React 18
- **Build Tool**: Vite 5
- **Routing**: React Router v6
- **Styling**: Tailwind CSS
- **Charts**: Recharts
- **HTTP**: Axios

## 📁 Project Structure

```
SmartSpend/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── agents/            # AI agents
│   │   ├── middleware/        # Rate limiting
│   │   ├── orchestrator/      # Workflow management
│   │   ├── routes/            # API endpoints
│   │   ├── services/          # Business logic
│   │   ├── utils/             # Helpers
│   │   ├── main.py            # FastAPI app
│   │   ├── models.py          # Database models
│   │   └── schemas.py         # Pydantic schemas
│   ├── migrations/            # Database migrations
│   ├── tests/                 # Test suite
│   ├── uploads/               # Receipt uploads
│   ├── .env                   # Configuration
│   └── requirements.txt       # Python dependencies
│
├── frontend/                   # React frontend
│   ├── src/
│   │   ├── components/        # UI components
│   │   ├── context/           # React context
│   │   ├── pages/             # Page components
│   │   ├── services/          # API services
│   │   └── utils/             # Helpers
│   ├── .env                   # Frontend config
│   └── package.json           # Node dependencies
│
├── documents/                  # Documentation
├── start-backend.ps1          # Backend launcher
├── start-frontend.ps1         # Frontend launcher
├── verify-setup.ps1           # Setup verification
└── README.md                  # This file
```

## 🔧 Configuration

### Backend (.env)
```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/expense_ai
UPLOAD_DIR=uploads
SECRET_KEY=your-secret-key
GROQ_API_KEY=your-groq-api-key
LLM_MODEL=llama-3.1-70b-versatile
LLM_TIMEOUT=30
LLM_MAX_RETRIES=3
```

### Frontend (.env)
```env
VITE_API_URL=http://localhost:8000
```

## 📝 API Endpoints

### Authentication
- `POST /auth/signup` - Create account
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout
- `GET /auth/me` - Get current user

### Expenses
- `GET /expenses` - List expenses
- `POST /expenses` - Create expense
- `PUT /expenses/{id}` - Update expense
- `DELETE /expenses/{id}` - Delete expense

### Budgets
- `GET /budgets` - List budgets
- `POST /budgets` - Create budget
- `PUT /budgets/{id}` - Update budget
- `GET /budgets/progress` - Budget progress

### Analytics
- `GET /analytics/summary` - Spending summary
- `GET /analytics/trends` - Spending trends
- `GET /analytics/category-breakdown` - Category analysis
- `GET /analytics/monthly-summary` - Monthly data

### AI Features
- `POST /chatbot/query` - Ask financial questions
- `GET /coach/summary` - Get coaching insights
- `GET /health-score` - Financial health score
- `GET /recurring/detect` - Detect recurring expenses

### Export
- `GET /export/expenses` - Export CSV
- `GET /export/monthly-report` - Generate PDF report

Full API documentation: http://127.0.0.1:8000/docs

## 🧪 Testing

```powershell
cd backend
pytest                          # Run all tests
pytest tests/test_auth.py      # Run specific test
pytest --cov=app tests/        # With coverage
```

## 🔒 Security Features

- ✅ Password hashing (bcrypt)
- ✅ Session-based authentication
- ✅ HTTP-only cookies
- ✅ Rate limiting (SlowAPI)
- ✅ SQL injection protection (SQLAlchemy ORM)
- ✅ CORS configuration
- ✅ Authentication logging
- ✅ User data isolation

## 📊 Database Schema

### Main Tables
- **users** - User accounts
- **user_sessions** - Active sessions
- **expenses** - Expense records
- **budgets** - Budget definitions
- **anomalies** - Detected anomalies
- **predictions** - Spending predictions
- **health_scores** - Financial health metrics
- **auth_logs** - Authentication audit trail

## 🐛 Troubleshooting

### PostgreSQL Issues
```powershell
# Check service
Get-Service postgresql*

# Start service
Start-Service postgresql-x64-16

# Verify database
psql -U postgres -c "\l"

# Create database if needed
psql -U postgres -c "CREATE DATABASE expense_ai;"
```

### Port Conflicts
```powershell
# Find process using port
netstat -ano | findstr :8000

# Kill process
taskkill /PID <PID> /F
```

### Dependency Issues
```powershell
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd frontend
npm install
```

## 📚 Documentation

- [QUICK_START.md](QUICK_START.md) - Quick start guide
- [POSTGRESQL_SETUP.md](POSTGRESQL_SETUP.md) - PostgreSQL setup
- [documents/API_REFERENCE.md](documents/API_REFERENCE.md) - API reference
- [documents/DEPLOYMENT.md](documents/DEPLOYMENT.md) - Deployment guide

## 🎯 Development

### Backend Development
```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --log-level debug
```

### Frontend Development
```powershell
cd frontend
npm run dev
```

### Database Migrations
```powershell
cd backend/migrations
python run_migrations.py
```

## 📦 Production Build

### Frontend
```powershell
cd frontend
npm run build
npm run preview
```

### Backend
```powershell
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## 📄 License

This project is for educational and demonstration purposes.

## 🙏 Acknowledgments

- FastAPI for the excellent web framework
- React team for the frontend library
- EasyOCR for OCR capabilities
- Groq for LLM API access
- PostgreSQL for reliable database

## 📞 Support

For issues:
1. Run `.\verify-setup.ps1` to diagnose
2. Check [QUICK_START.md](QUICK_START.md)
3. Review [POSTGRESQL_SETUP.md](POSTGRESQL_SETUP.md)
4. Check API docs at http://127.0.0.1:8000/docs

---

**Status**: ✅ Production Ready

**Version**: 1.0.0

**Last Updated**: 2024

Made with ❤️ for better financial management
