import createClient from 'openapi-fetch';
import type { components, paths } from './generated';

export const api = createClient<paths>({ baseUrl: '' });
export type Workspace = components['schemas']['Workspace'];
export type Trial = components['schemas']['Trial'];
export type Criterion = components['schemas']['Criterion'];
export type Patient = components['schemas']['Patient'];
export type Job = components['schemas']['Job'];
export type Review = components['schemas']['Review'];
export type ReviewRequest = components['schemas']['ReviewRequest'];
export type Replay = components['schemas']['Replay'];
export type Metrics = components['schemas']['Metrics'];
export type Recheck = components['schemas']['Recheck'];

export function unwrap<T>(data: T | undefined, error: unknown, fallback: string): T {
  if (data !== undefined) return data;
  if (error && typeof error === 'object' && 'detail' in error && typeof error.detail === 'string') {
    throw new Error(error.detail);
  }
  throw new Error(fallback);
}
