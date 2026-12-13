import type { Exercise, LastExercise, PbGroup, ProgressPoint, Routine, SetLog, WorkoutSession } from "./types";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      ...init,
      headers: { "Content-Type": "application/json", "X-Lightweight-Request": "1", ...init.headers }
    });
  } catch {
    throw new Error("No se pudo conectar con la API. Comprueba que el servidor local está en marcha.");
  }
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/api/auth/")) window.dispatchEvent(new Event("lightweight:unauthorized"));
    let detail = response.statusText;
    try { detail = (await response.json()).detail || detail; } catch { /* response is not JSON */ }
    throw new Error(detail);
  }
  return response.status === 204 ? (undefined as T) : response.json() as Promise<T>;
}

export const api = {
  me: () => request<{ id: number; email: string }>("/api/auth/me"),
  register: (email: string, password: string) => request<{ id: number; email: string }>("/api/auth/register", { method: "POST", body: JSON.stringify({ email, password }) }),
  login: (email: string, password: string) => request<{ id: number; email: string }>("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  logout: () => request<void>("/api/auth/logout", { method: "POST" }),
  pbGroups: () => request<PbGroup[]>("/api/pb-groups"),
  createPbGroup: (name: string, emoji: string) => request<PbGroup>("/api/pb-groups", {
    method: "POST", body: JSON.stringify({ name, emoji })
  }),
  updatePbGroup: (id: number, data: { name?: string; emoji?: string }) => request<PbGroup>(`/api/pb-groups/${id}`, {
    method: "PATCH", body: JSON.stringify(data)
  }),
  reorderPbGroups: (ids: number[]) => request<PbGroup[]>("/api/pb-groups/reorder", {
    method: "PUT", body: JSON.stringify({ ids })
  }),
  reorderPbGroupExercises: (groupId: number, exerciseIds: number[]) => request<void>(`/api/pb-groups/${groupId}/exercises/reorder`, {
    method: "PUT", body: JSON.stringify({ exercise_ids: exerciseIds })
  }),
  deletePbGroup: (id: number) => request<void>(`/api/pb-groups/${id}`, { method: "DELETE" }),
  exercises: () => request<Exercise[]>("/api/exercises"),
  createExercise: (name: string, muscle_group: string, current_weight = 0, current_reps = 0) =>
    request<Exercise>("/api/exercises", {
      method: "POST",
      body: JSON.stringify({ name, muscle_group, current_weight, current_reps })
    }),
  updateExercise: (id: number, data: { name?: string; muscle_group?: string; pb_group_ids?: number[]; notes?: string; current_weight?: number; current_reps?: number }) =>
    request<Exercise>(`/api/exercises/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteExercise: (id: number) => request<void>(`/api/exercises/${id}`, { method: "DELETE" }),
  routines: () => request<Routine[]>("/api/routines"),
  createRoutine: (name: string, description: string) => request<Routine>("/api/routines", { method: "POST", body: JSON.stringify({ name, description }) }),
  updateRoutine: (id: number, data: { name?: string; description?: string }) => request<Routine>(`/api/routines/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteRoutine: (id: number) => request<void>(`/api/routines/${id}`, { method: "DELETE" }),
  addRoutineExercise: (routineId: number, data: { exercise_id: number; target_sets: number; target_reps: number; target_weight: number }) => request<Routine>(`/api/routines/${routineId}/exercises`, { method: "POST", body: JSON.stringify(data) }),
  updateRoutineExercise: (routineId: number, linkId: number, data: { target_sets?: number; target_reps?: number; target_weight?: number; notes?: string }) => request<Routine>(`/api/routines/${routineId}/exercises/${linkId}`, { method: "PATCH", body: JSON.stringify(data) }),
  removeRoutineExercise: (routineId: number, linkId: number) => request<Routine>(`/api/routines/${routineId}/exercises/${linkId}`, { method: "DELETE" }),
  sessions: () => request<WorkoutSession[]>("/api/sessions?limit=100"),
  session: (id: number) => request<WorkoutSession>(`/api/sessions/${id}`),
  createSession: (data: { name?: string; routine_id?: number; notes?: string }) => request<WorkoutSession>("/api/sessions", { method: "POST", body: JSON.stringify(data) }),
  updateSession: (id: number, data: { name?: string; notes?: string }) => request<WorkoutSession>(`/api/sessions/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteSession: (id: number) => request<void>(`/api/sessions/${id}`, { method: "DELETE" }),
  addSessionExercise: (sessionId: number, exercise_id: number) => request<WorkoutSession>(`/api/sessions/${sessionId}/exercises`, { method: "POST", body: JSON.stringify({ exercise_id }) }),
  updateSessionExercise: (id: number, notes: string) => request<{ ok: true }>(`/api/session-exercises/${id}`, { method: "PATCH", body: JSON.stringify({ notes }) }),
  deleteSessionExercise: (id: number) => request<void>(`/api/session-exercises/${id}`, { method: "DELETE" }),
  addSet: (id: number, weight: number, reps: number) => request<SetLog>(`/api/session-exercises/${id}/sets`, { method: "POST", body: JSON.stringify({ weight, reps }) }),
  deleteSet: (id: number) => request<void>(`/api/sets/${id}`, { method: "DELETE" }),
  progress: (exerciseId: number) => request<ProgressPoint[]>(`/api/progress/${exerciseId}`),
  last: (exerciseId: number) => request<LastExercise>(`/api/last/${exerciseId}`)
};
