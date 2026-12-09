import "@mantine/core/styles.css";
import "@mantine/notifications/styles.css";
import "./brand/fonts.css";
import "./brand/tokens.css";
import "./brand/mantine.css";
import "./app.css";
import { MantineProvider, useComputedColorScheme } from "@mantine/core";
import { Notifications } from "@mantine/notifications";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { type ReactElement, StrictMode, useLayoutEffect } from "react";
import { LucideProvider } from "lucide-react";
import { createRoot } from "react-dom/client";
import { Shell } from "./components/Shell";
import { ItemView } from "./pages/ItemView";
import { Project } from "./pages/Project";
import { Projects } from "./pages/Projects";
import { EntityView, Registry } from "./pages/Registry";
import { RunView } from "./pages/RunView";
import { Voice } from "./pages/Voice";
import { Cvs } from "./pages/Cvs";
import { Settings } from "./pages/Settings";
import { type Route, useRoute } from "./router";
import { theme } from "./theme";

const client = new QueryClient({ defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } } });

function Page({ route }: { route: Route }): ReactElement {
  switch (route.page) {
    case "project":
      return <Project id={route.id} tab={route.tab} />;
    case "run":
      return <RunView id={route.id} />;
    case "item":
      return <ItemView id={route.id} />;
    case "voice":
      return <Voice />;
    case "cvs":
      return <Cvs />;
    case "registry":
      return <Registry />;
    case "settings":
      return <Settings />;
    case "entity":
      return <EntityView id={route.id} />;
    case "projects":
      return <Projects />;
  }
}

/** Mirrors Mantine's colour scheme onto the SGON theme attribute that tokens.css keys on. */
function useBrandTheme(): void {
  const scheme = useComputedColorScheme("light");
  // A layout effect, so children's passive effects (the graph reads colours) see the new theme.
  useLayoutEffect(() => {
    document.documentElement.dataset.theme = scheme === "dark" ? "enamel" : "paper";
  }, [scheme]);
}

function App(): ReactElement {
  useBrandTheme();
  const route = useRoute();
  return (
    <Shell route={route}>
      <Page key={JSON.stringify(route)} route={route} />
    </Shell>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <MantineProvider theme={theme} defaultColorScheme="auto">
      <Notifications position="top-right" transitionDuration={180} />
      <QueryClientProvider client={client}>
        {/* Lucide at stroke 1.75 (BRANDBOOK 8); square caps and mitred joins come from app.css. */}
        <LucideProvider strokeWidth={1.75}>
          <App />
        </LucideProvider>
      </QueryClientProvider>
    </MantineProvider>
  </StrictMode>,
);
