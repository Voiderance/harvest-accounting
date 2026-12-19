import { Link, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Analytics from "./pages/Analytics";
import Directory from "./pages/Directories";
import { BatchList, BatchPage } from "./pages/Batches";
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Analytics key="dashboard" />} />
        <Route path="report" element={<Analytics key="report" report />} />
        <Route path="crops" element={<Directory key="crops" />} />
        <Route path="storage" element={<Directory key="storage" storage />} />
        <Route path="batches" element={<BatchList />} />
        <Route path="batches/:id" element={<BatchPage />} />
        <Route
          path="*"
          element={
            <>
              <h1>Страница не найдена</h1>
              <p>Такого раздела нет в журнале.</p>
              <Link className="button" to="/">
                На главную
              </Link>
            </>
          }
        />
      </Route>
    </Routes>
  );
}
