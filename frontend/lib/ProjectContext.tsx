"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { apiUrl } from "@/lib/api";

type Project = {
  id: string;
  name: string;
};

type ProjectContextValue = {
  activeProject: Project | null;
  setActiveProject: (project: Project) => void;
  projects: Project[];
  isLoading: boolean;
};

const ProjectContext = createContext<ProjectContextValue | undefined>(undefined);

export function ProjectProvider({ children }: { children: ReactNode }) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const activeProject = useMemo(
    () => projects.find((project) => project.id === activeProjectId) ?? null,
    [projects, activeProjectId]
  );

  useEffect(() => {
    const loadProjects = async () => {
      try {
        setIsLoading(true);
        const response = await fetch(apiUrl("/projects"), {
          method: "GET",
        });

        if (!response.ok) {
          throw new Error("Projekte konnten nicht geladen werden.");
        }

        const data = (await response.json()) as Project[];
        setProjects(data);

        const storedProjectId = localStorage.getItem("activeProjectId");
        const selectedProjectId =
          data.find((project) => project.id === storedProjectId)?.id ??
          data.find((project) => project.id === "default")?.id ??
          data[0]?.id ??
          null;

        setActiveProjectId(selectedProjectId);
      } catch (error) {
        console.error("Fehler beim Laden der Projekte:", error);
        setProjects([]);
        setActiveProjectId(null);
      } finally {
        setIsLoading(false);
      }
    };

    void loadProjects();
  }, []);

  useEffect(() => {
    if (activeProject) {
      localStorage.setItem("activeProjectId", activeProject.id);
    }
  }, [activeProject]);

  const setActiveProject = useCallback((project: Project) => {
    setActiveProjectId(project.id);
  }, []);

  const value = useMemo<ProjectContextValue>(
    () => ({
      activeProject,
      setActiveProject,
      projects,
      isLoading,
    }),
    [activeProject, setActiveProject, projects, isLoading]
  );

  return <ProjectContext.Provider value={value}>{children}</ProjectContext.Provider>;
}

export function useProject(): ProjectContextValue {
  const context = useContext(ProjectContext);

  if (!context) {
    throw new Error("useProject muss innerhalb von ProjectProvider verwendet werden.");
  }

  return context;
}
