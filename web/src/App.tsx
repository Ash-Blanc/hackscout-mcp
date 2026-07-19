import { Nav } from "./components/Nav";
import { Hero } from "./components/Hero";
import { Capabilities } from "./components/Capabilities";
import { Agents } from "./components/Agents";
import { Workflow } from "./components/Workflow";
import { Install } from "./components/Install";
import { Footer } from "./components/Footer";
import { useScrollProgress } from "./lib/motion";
import { DocsPage } from "./pages/DocsPage";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";

export default function App() {
  const progress = useScrollProgress();
  const path = window.location.pathname.replace(/\/$/, "") || "/";

  if (path === "/docs") return <DocsPage />;
  if (path === "/auth") return <AuthPage />;
  if (path === "/dashboard") return <DashboardPage />;

  return (
    <div className="site-bg">
      <div className="grain" aria-hidden="true" />
      <div
        className="progress-bar"
        style={{ transform: `scaleX(${progress})` }}
        aria-hidden="true"
      />
      <div className="site-content">
        <Nav />
        <main>
          <Hero />
          <Capabilities />
          <Agents />
          <Workflow />
          <Install />
          <Footer />
        </main>
      </div>
    </div>
  );
}
