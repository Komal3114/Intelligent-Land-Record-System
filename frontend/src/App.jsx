import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";

import DashboardPage from "./pages/DashboardPage";
import LandRecordsPage from "./pages/LandRecordsPage";
import LoginPage from "./pages/LoginPage";
import ManualVerificationPage from "./pages/ManualVerificationPage";
import OcrExtractionPage from "./pages/OcrExtractionPage";
import RecordDetailsPage from "./pages/RecordDetailsPage";
import RegisterPage from "./pages/RegisterPage";
import ReportsPage from "./pages/ReportsPage";
import SettingsPage from "./pages/SettingsPage";
import UploadDocumentPage from "./pages/UploadDocumentPage";
import UserManagementPage from "./pages/UserManagementPage";
import ValidationResultsPage from "./pages/ValidationResultsPage";

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route element={<ProtectedRoute />}>
              <Route element={<Layout />}>
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/upload" element={<UploadDocumentPage />} />
                <Route path="/ocr-extraction" element={<OcrExtractionPage />} />
                <Route path="/ocr-extraction/:documentId" element={<OcrExtractionPage />} />
                <Route path="/validation" element={<ValidationResultsPage />} />
                <Route path="/validation/:recordId" element={<ValidationResultsPage />} />
                <Route path="/verification" element={<ManualVerificationPage />} />
                <Route path="/verification/:recordId" element={<ManualVerificationPage />} />
                <Route path="/records" element={<LandRecordsPage />} />
                <Route path="/records/:id" element={<RecordDetailsPage />} />
                <Route path="/reports" element={<ReportsPage />} />
                <Route path="/settings" element={<SettingsPage />} />

                <Route element={<ProtectedRoute adminOnly />}>
                  <Route path="/users" element={<UserManagementPage />} />
                </Route>
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
}
