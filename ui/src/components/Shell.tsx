import {
  ActionIcon,
  AppShell,
  Badge,
  Burger,
  Button,
  Group,
  NavLink,
  ScrollArea,
  Tooltip,
  useComputedColorScheme,
  useMantineColorScheme,
} from "@mantine/core";
import { useDisclosure } from "@mantine/hooks";
import { BookUserIcon, FeatherIcon, FileUserIcon, MoonIcon, PlusIcon, SettingsIcon, SunIcon } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import type { ReactElement, ReactNode } from "react";
import { get, type Project } from "../api";
import { NewProjectModal } from "../pages/Projects";
import { href, type Route } from "../router";
import { ModeBadge } from "./common";

export function Shell({ route, children }: { route: Route; children: ReactNode }): ReactElement {
  const [navOpen, nav] = useDisclosure();
  const [creating, create] = useDisclosure();
  const projects = useQuery({ queryKey: ["projects"], queryFn: () => get<Project[]>("/api/projects") });
  const projectId = route.page === "project" ? route.id : null;

  return (
    <AppShell header={{ height: 56 }} navbar={{ width: 270, breakpoint: "sm", collapsed: { mobile: !navOpen } }} padding="lg">
      <AppShell.Header className="app-band" data-theme="enamel">
        <Group h="100%" px="md" justify="space-between" wrap="nowrap">
          <Group gap="sm" wrap="nowrap">
            <Burger opened={navOpen} onClick={nav.toggle} hiddenFrom="sm" size="sm" color="var(--ink)" aria-label="Menu" />
            <a href={href.projects()} className="lockup" aria-label="mozg-outreach, by SGON.AI">
              {/* A drafting registration mark with the found lead in gold at its centre. */}
              <svg className="lockup__mark" viewBox="0 0 64 64" aria-hidden>
                <g fill="none" stroke="currentColor" strokeWidth={5} strokeLinecap="square" strokeLinejoin="miter">
                  <rect x={14} y={14} width={36} height={36} />
                  <path d="M32 2v10M32 52v10M2 32h10M52 32h10" />
                </g>
                <rect x={27} y={27} width={10} height={10} fill="var(--signal)" />
              </svg>
              <span className="lockup__name">mozg-outreach</span>
              <span className="label" aria-hidden>
                by SGON.AI
              </span>
            </a>
          </Group>
          <Group gap="sm" wrap="nowrap">
            <Tooltip label="Every letter stays a draft. Nothing is ever sent.">
              <Badge variant="outline" color="idle" visibleFrom="xs">
                drafts only
              </Badge>
            </Tooltip>
            <SchemeToggle />
          </Group>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="sm" className="app-rail" data-theme="enamel">
        <AppShell.Section>
          <Group justify="space-between" px="xs" mb={4}>
            <span className="label">Projects</span>
            <Tooltip label="New project">
              <ActionIcon variant="subtle" size="sm" onClick={create.open} aria-label="New project">
                <PlusIcon size={16} />
              </ActionIcon>
            </Tooltip>
          </Group>
        </AppShell.Section>
        <AppShell.Section grow component={ScrollArea}>
          {projects.data?.map((p) => (
            <NavLink
              key={p.id}
              href={href.project(p.id)}
              label={p.name}
              active={p.id === projectId}
              rightSection={<ModeBadge mode={p.mode} />}
              onClick={nav.close}
            />
          ))}
          {projects.data?.length === 0 && (
            <Button variant="default" fullWidth leftSection={<PlusIcon size={16} />} onClick={create.open}>
              New project
            </Button>
          )}
        </AppShell.Section>
        <AppShell.Section pt="sm" style={{ borderTop: "1px solid var(--rule)" }}>
          <NavLink
            href={href.registry()}
            label="People and companies"
            leftSection={<BookUserIcon size={18} />}
            active={route.page === "registry" || route.page === "entity"}
            onClick={nav.close}
          />
          <NavLink href={href.cvs()} label="Your CVs" leftSection={<FileUserIcon size={18} />} active={route.page === "cvs"} onClick={nav.close} />
          <NavLink href={href.voice()} label="Your voice" leftSection={<FeatherIcon size={18} />} active={route.page === "voice"} onClick={nav.close} />
          <NavLink href={href.settings()} label="Settings" leftSection={<SettingsIcon size={18} />} active={route.page === "settings"} onClick={nav.close} />
        </AppShell.Section>
      </AppShell.Navbar>

      <AppShell.Main>{children}</AppShell.Main>
      <NewProjectModal opened={creating} onClose={create.close} />
    </AppShell>
  );
}

function SchemeToggle(): ReactElement {
  const { setColorScheme } = useMantineColorScheme();
  const scheme = useComputedColorScheme("light");
  const dark = scheme === "dark";
  return (
    <Tooltip label={dark ? "Light theme" : "Dark theme"}>
      <ActionIcon variant="default" size="lg" onClick={() => setColorScheme(dark ? "light" : "dark")} aria-label="Toggle color scheme">
        {dark ? <SunIcon size={18} /> : <MoonIcon size={18} />}
      </ActionIcon>
    </Tooltip>
  );
}
