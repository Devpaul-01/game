import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

function CaseFile() {
  return (
    <main>
      <h1>Archive of Small Alibis</h1>
      <p>The Empty Case</p>
    </main>
  );
}

const root = document.getElementById("root");
if (!root) {
  throw new Error("Missing application root.");
}

createRoot(root).render(
  <StrictMode>
    <CaseFile />
  </StrictMode>,
);
