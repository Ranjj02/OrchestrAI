import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { api, Job, Progress } from "./api";
import { isActive } from "./format";

/** One research job, updated live while the agents work on it. */
export function useJob(id: string) {
  const queries = useQueryClient();
  const query = useQuery({ queryKey: ["job", id], queryFn: () => api.job(id) });
  const active = !!query.data && isActive(query.data.status);

  useEffect(() => {
    if (!active) return;
    const stream = new EventSource(`/api/research/${id}/events`);
    stream.onmessage = (event) => {
      const progress: Progress = JSON.parse(event.data);
      if (isActive(progress.status)) {
        queries.setQueryData<Job>(["job", id], (job) => job && { ...job, ...progress });
      } else {
        // Finished or waiting for the user: get the full result
        stream.close();
        queries.invalidateQueries({ queryKey: ["job", id] });
        queries.invalidateQueries({ queryKey: ["jobs"] });
        queries.invalidateQueries({ queryKey: ["analytics"] });
      }
    };
    stream.onerror = () => {
      // The browser reconnects by itself unless the server refused
      if (stream.readyState === EventSource.CLOSED) {
        queries.invalidateQueries({ queryKey: ["job", id] });
      }
    };
    return () => stream.close();
  }, [id, active, queries]);

  return query;
}
