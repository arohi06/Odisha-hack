import react from '@vitejs/plugin-react';
import { startVitest } from 'vitest/node';

await startVitest('test', [], {
  config: false,
  run: true,
  environment: 'jsdom',
  maxWorkers: 1,
  minWorkers: 1,
}, { plugins: [react()] });
