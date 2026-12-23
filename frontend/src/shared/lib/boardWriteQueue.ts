// Queue to run board writes one after another.
let queue: Promise<unknown> = Promise.resolve()

export function enqueueBoardWrite<T>(task: () => Promise<T>): Promise<T> {
  const run = queue.then(task)
  queue = run.catch(() => undefined)
  return run
}

/** Resolves once no write is queued or running, including ones queued while waiting. */
export async function boardWritesIdle() {
  let last
  do {
    last = queue
    await last
  } while (last !== queue)
}
