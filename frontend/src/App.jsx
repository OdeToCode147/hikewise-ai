import { useEffect } from "react";
import { Link, NavLink, Route, Routes, useLocation } from "react-router";

import AboutPage from "./pages/AboutPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import MapPage from "./pages/MapPage.jsx";
import MyPhotoPage from "./pages/MyPhotoPage.jsx";

function NotFound() {
  return (
    <main className="page">
      <h1>Page not found</h1>
      <p>
        Go back to the <Link to="/">homepage</Link> or open the{" "}
        <Link to="/map">map</Link>.
      </p>
    </main>
  );
}

export default function App() {
  const { pathname } = useLocation();
  // The braces matter: some browsers return a promise from scrollTo, and React
  // only accepts a clean-up function here.
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className={pathname === "/map" ? "app full-height" : "app"}>
      <header className="masthead">
        <Link to="/" className="brand">
          <img src="/logo.svg" alt="" width="44" height="28" />
          Hikewise
        </Link>
        <nav aria-label="Main">
          <NavLink to="/map">Map</NavLink>
          <NavLink to="/about">About</NavLink>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/map" element={<MapPage />} />
        <Route path="/photo/:id" element={<MyPhotoPage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </div>
  );
}
