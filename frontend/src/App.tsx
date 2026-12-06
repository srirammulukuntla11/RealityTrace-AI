import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ToastProvider } from './components/ToastProvider'
import { AppLayout } from './layouts/AppLayout'
import { CreateInvestigationPage } from './pages/CreateInvestigationPage'
import { DashboardPage } from './pages/DashboardPage'
import { EvidenceViewerPage } from './pages/EvidenceViewerPage'
import { InvestigationsPage } from './pages/InvestigationsPage'
import { InvestigationWorkspacePage } from './pages/InvestigationWorkspacePage'

export function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <AppLayout>
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/investigations" element={<InvestigationsPage />} />
            <Route path="/investigations/new" element={<CreateInvestigationPage />} />
            <Route path="/investigations/:id" element={<InvestigationWorkspacePage />} />
            <Route
              path="/investigations/:id/evidence/:evidenceId"
              element={<EvidenceViewerPage />}
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AppLayout>
      </BrowserRouter>
    </ToastProvider>
  )
}

export default App
