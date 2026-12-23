export const DOWNLOAD_TIMEOUT_MS = 15_000;

export type LoadProblem = "missing" | "unreachable" | "invalid";

export type Fetcher = (url: URL, init: { signal?: AbortSignal }) => Promise<Response>;

export class DataLoadError extends Error {
  readonly problem: LoadProblem;

  constructor(problem: LoadProblem, detail: string, options?: ErrorOptions) {
    super(`${problem}: ${detail}`, options);
    this.problem = problem;
  }
}

export async function fetchJson(url: URL, fetcher: Fetcher, signal?: AbortSignal): Promise<unknown> {
  const content = await download(url, fetcher, signal);
  try {
    return JSON.parse(content);
  } catch (error) {
    throw new DataLoadError("invalid", `${url} is not JSON`, { cause: error });
  }
}

async function download(url: URL, fetcher: Fetcher, signal?: AbortSignal): Promise<string> {
  let response: Response;
  try {
    response = await fetcher(url, { signal: withDeadline(signal) });
  } catch (error) {
    throw new DataLoadError("unreachable", String(url), { cause: error });
  }

  if (!response.ok) {
    throw new DataLoadError(response.status === 404 ? "missing" : "unreachable", `${response.status} on ${url}`);
  }

  try {
    return await response.text();
  } catch (error) {
    throw new DataLoadError("unreachable", String(url), { cause: error });
  }
}

function withDeadline(signal?: AbortSignal): AbortSignal {
  const deadline = AbortSignal.timeout(DOWNLOAD_TIMEOUT_MS);

  return signal ? AbortSignal.any([signal, deadline]) : deadline;
}
