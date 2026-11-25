/**
 * Note: When using the Node.JS APIs, the config file
 * doesn't apply. Instead, pass options directly to the APIs.
 *
 * All configuration options: https://remotion.dev/docs/config
 */

import { Config } from "@remotion/cli/config";
import { enableTailwind } from '@remotion/tailwind-v4';

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.overrideBundlerConfig(enableTailwind);

// Webpack's persistent disk cache hits an intermittent wasm-hash TypeError on
// this machine (Node 24 + this webpack version) when it reads a stale cache
// entry -- pipeline.py used to work around it by wiping node_modules/.cache
// before every render, which defeats the cache anyway. Disabling it here
// removes the crash class instead of dodging it every run.
Config.setCachingEnabled(false);
