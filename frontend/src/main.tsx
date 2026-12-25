import React from "react";
import ReactDOM from "react-dom/client";
import "house-ui/tokens.css";
import "house-ui/fonts.css";
import "house-ui/style.css";
import "./styles/app.css";
import App from "./App";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
