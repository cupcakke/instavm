
---
title: "TypeScript SDK | InstaVM Documentation"

Skip to main content

On this page

A comprehensive TypeScript/JavaScript client library for InstaVM's code execution and browser automation APIs. The official InstaVM TypeScript SDK provides a modern, promise-based interface with full TypeScript support.

## Features ​

- **Code Execution**: Run Python, Bash, and other languages in secure cloud environments
- **Browser Automation**: Control web browsers for testing, scraping, and automation
- **Session Management**: Automatic session creation and persistent execution contexts
- **VM Lifecycle**: Create/list/update/delete/clone/snapshot VMs
- **Volumes**: Persistent storage lifecycle, files, checkpoints, and VM attachments
- **Snapshots**: Build from OCI images with build args (env vars + Git clone)
- **Shares & Domains**: Create/update shares and custom domains
- **Computer Use**: Viewer URL and proxy endpoints
- **File Operations**: Upload files to execution environments
- **Platform APIs**: API keys, audit logs, and webhooks
- **Async Support**: Execute commands asynchronously for long-running tasks
- **Error Handling**: Comprehensive exception hierarchy for different failure modes
- **TypeScript Support**: Full type safety with comprehensive TypeScript definitions
- **Modern JavaScript**: ES modules, CommonJS, and UMD support

## Installation ​

```bash
npm install instavm
```

## Quick Start ​

### Code Execution ​

```typescript
import { InstaVM, ExecutionError, NetworkError } from 'instavm';

// Create client with automatic session management
const client = new InstaVM('your_api_key');

try {
    // Execute a command
    const result = await client.execute("print(100**100)");
    console.log(result);

    // Get usage info for the session
    const usage = await client.getUsage();
    console.log(usage);

} catch (error) {
    if (error instanceof ExecutionError) {
        console.log(`Code execution failed: ${error.message}`);
    } else if (error instanceof NetworkError) {
        console.log(`Network issue: ${error.message}`);
    }
} finally {
    await client.dispose();

### File Upload ​

import { InstaVM } from 'instavm';


// Upload files to the execution environment
const files = [\
    {\
        name: 'script.py',\
        content: 'print("Hello from uploaded file!")',\
        path: '/remote/path/script.py'\
    }\
];

const result = await client.upload(files);

// Execute the uploaded file
const execution = await client.execute('python /remote/path/script.py', {
    language: 'bash'
});
console.log(execution.output);

## Client Configuration ​

### Basic Configuration ​


// Default configuration

// Custom configuration with options
const client = new InstaVM('your_api_key', {
    baseURL: '',  // Default: ''
    timeout: 300000,                    // Default: 300000 (5 minutes)
    maxRetries: 3,                      // Default: 3
    retryDelay: 1000                    // Default: 1000ms

### Using Environment Variables ​


// Set API key via environment variable
process.env.INSTAVM_API_KEY = 'your_api_key';
const client = new InstaVM(process.env.INSTAVM_API_KEY);

## Error Handling ​

import {
    InstaVM,
    AuthenticationError,
    RateLimitError,
    SessionError,
    QuotaExceededError
} from 'instavm';

    const client = new InstaVM('invalid_key');
    await client.execute('print("test")');
    if (error instanceof AuthenticationError) {
        console.log("Invalid API key");
    } else if (error instanceof RateLimitError) {
        console.log(`Rate limit exceeded - retry after ${error.retryAfter} seconds`);
    } else if (error instanceof QuotaExceededError) {
        console.log("Usage quota exceeded");
    } else if (error instanceof SessionError) {
        console.log(`Session error: ${error.message}`);

## Async Execution ​



// Execute command asynchronously (returns task info)
const result = await client.executeAsync("sleep 5 && echo 'Long task complete!'", {

console.log(`Task ${result.taskId} status: ${result.status}`);
console.log(`Output so far: ${result.output}`);

## Infrastructure managers ​

The SDK exposes manager APIs aligned with the REST surface:

- `client.vms`
- `client.volumes`
- `client.snapshots`
- `client.shares`
- `client.customDomains`
- `client.computerUse`
- `client.apiKeys`
- `client.audit`
- `client.webhooks`

### VM, clone, and snapshots ​

const vm = await client.vms.create(
  { vm_lifetime_seconds: 3600, memory_mb: 2048, vcpu_count: 2 },
  true
);

const cloned = await client.vms.clone(vm.vm_id, { snapshot_name: 'clone-seed' }, true);
const vmSnap = await client.vms.snapshot(vm.vm_id, { name: 'runtime-snap' }, true);

const imageSnap = await client.snapshots.create({
  oci_image: 'docker.io/library/python:3.11-slim',
  name: 'py311-snap',
  build_args: {
    git_clone_url: '',
    git_clone_branch: 'main',
    envs: { APP_ENV: 'staging' },
    post_build_cmd: 'pip install -r /app/repo/requirements.txt'

### Volumes, files, checkpoints, and VM mounts ​

const volume = await client.volumes.create({
  name: 'project-data',
  quota_bytes: 10 * 1024 * 1024 * 1024,
const volumeId = String(volume.id);

await client.volumes.list(true); // refresh_usage=true
await client.volumes.get(volumeId, true);
await client.volumes.update(volumeId, {
  name: 'project-data-v2',
  quota_bytes: 20 * 1024 * 1024 * 1024,

await client.volumes.uploadFile(volumeId, {
  filePath: './README.md',
  path: 'docs/README.md',
  overwrite: true,

const files = await client.volumes.listFiles(volumeId, {
  prefix: 'docs/',
  recursive: true,
  limit: 1000,

const file = await client.volumes.downloadFile(volumeId, 'docs/README.md');
await client.volumes.deleteFile(volumeId, 'docs/README.md');

const checkpoint = await client.volumes.createCheckpoint(volumeId, { name: 'pre-release' });
await client.volumes.listCheckpoints(volumeId);
await client.volumes.deleteCheckpoint(volumeId, String(checkpoint.id));

const vm = await client.vms.create({}, true);
const vmId = String(vm.vm_id);

await client.vms.mountVolume(
  vmId,
  {
    volume_id: volumeId,
    mount_path: '/data',
    mode: 'rw',
    checkpoint_id: String(checkpoint.id),
  },

await client.vms.listVolumes(vmId);
await client.vms.unmountVolume(vmId, volumeId, '/data', true);
await client.volumes.delete(volumeId);

console.log(files.length, file.filename, file.content.length);

### Shares, computer use, and platform APIs ​

const share = await client.shares.create({ port: 3000, is_public: true });
await client.customDomains.create({
  domain: 'app.example.com',
  share_id: share.share_id,
  dns_provider: 'cloudflare',
  dns_credentials: { CLOUDFLARE_API_TOKEN: 'token' }

const viewer = await client.computerUse.viewerUrl('session_123');
const state = await client.computerUse.get('session_123', 'state');

const key = await client.apiKeys.create({ description: 'ci-key' });
const events = await client.audit.events({ limit: 20, status: 'success' });
const endpoint = await client.webhooks.createEndpoint({
  event_patterns: ['vm.*', 'snapshot.*']

## Browser Automation ​

### Basic Browser Usage ​



// Create browser session
const session = await client.browser.createSession({
    viewportWidth: 1920,
    viewportHeight: 1080

// Navigate to website
await session.navigate('');

// Take screenshot
const screenshot = await session.screenshot();
console.log(`Screenshot captured: ${screenshot.length} chars`);

// Extract page data
const elements = await session.extractElements('h1, p', ['text', 'href']);
console.log('Page content:', elements);

// Clean up
await session.close();

### Advanced Browser Interactions ​

// Navigate with options
await session.navigate('', {
    waitTimeout: 30000,
    waitUntil: 'networkidle'

// Fill login form
await session.fill('input[name="login"]', 'username');
await session.fill('input[name="password"]', 'password');

// Click submit button
await session.click('input[type="submit"]');

// Wait for navigation
await session.wait({ type: 'navigation' });

// Scroll to load more content
await session.scroll({ y: 1000 });

// Extract dynamic content
const repos = await session.extractElements('.repo-list-item', ['text']);
console.log('Repositories found:', repos.length);

### Browser Session Management ​

// Create session with custom options
    viewportWidth: 1280,
    viewportHeight: 720,
    userAgent: 'CustomBot/1.0'

// Session supports event listeners
session.on('navigation', (result) => {
    console.log(`Navigated to: ${result.url}`);
    console.log(`Page title: ${result.title}`);

session.on('error', (error) => {
    console.error('Session error:', error.message);

session.on('close', () => {
    console.log('Session closed');

// Check if session is still active
if (session.isActive) {

### Context Manager Pattern ​

// Use browser session with automatic cleanup

async function automateWebsite() {
    const session = await client.browser.createSession();


        // Fill and submit form
        await session.fill('input[name="custname"]', 'John Doe');
        await session.fill('input[name="custtel"]', '555-1234');

        // Wait for result
        await session.wait({ type: 'visible', selector: 'pre' });

        // Extract result
        const result = await session.extractElements('pre', ['text']);
        return result[0]?.text;


const result = await automateWebsite();
console.log('Form submission result:', result);

## CommonJS Usage ​

For projects using CommonJS:

```javascript
const { InstaVM, AuthenticationError } = require('instavm');

async function main() {

        const result = await client.execute('print("Hello from CommonJS!")');
        console.log(result.output);
            console.error('Authentication failed');

main().catch(console.error);

## API Reference ​

### InstaVM Client ​

class InstaVM {
    constructor(apiKey: string, options?: InstaVMOptions)

    // Code execution
    execute(command: string, options?: ExecuteOptions): Promise<ExecutionResult>
    executeAsync(command: string, options?: ExecuteOptions): Promise<AsyncExecutionResult>

    // File operations
    upload(files: FileUpload[], options?: UploadOptions): Promise<UploadResult>

    // Session management
    createSession(): Promise<string>
    closeSession(sessionId?: string): Promise<void>
    getUsage(sessionId?: string): Promise<UsageStats>

    // Browser automation
    browser: BrowserManager

    // Properties
    readonly sessionId: string | null

    // Cleanup
    dispose(): Promise<void>

### Configuration Options ​

interface InstaVMOptions {
    baseURL?: string;        // Default: ''
    timeout?: number;        // Default: 300000 (5 minutes)
    maxRetries?: number;     // Default: 3
    retryDelay?: number;     // Default: 1000ms

interface ExecuteOptions {
    language?: 'python' | 'bash';  // Default: 'python'
    timeout?: number;               // Default: 15 seconds
    sessionId?: string;             // Use specific session

### Error Types ​

The SDK provides comprehensive error handling:

    InstaVMError,           // Base error class
    AuthenticationError,    // API key issues
    RateLimitError,        // Rate limiting (has retryAfter property)
    QuotaExceededError,    // Usage quota exceeded
    NetworkError,          // Connection issues
    ExecutionError,        // Code execution failures
    SessionError,          // Session management issues
    BrowserError,          // General browser errors
    BrowserSessionError,   // Browser session issues
    BrowserInteractionError, // Browser interaction failures
    BrowserTimeoutError,   // Browser operation timeouts
    BrowserNavigationError, // Navigation failures
    ElementNotFoundError   // Element selection issues (has selector property)

## Requirements ​

- **Node.js 16+** (specified in package.json engines)
- **TypeScript 5+** (for TypeScript projects)

## Best Practices ​

### Resource Management ​

// Always dispose of the client when done
    // Your automation code
    await client.dispose(); // Closes all sessions and cleans up

// Or use a wrapper function
async function withInstaVM(apiKey: string, callback: (client: InstaVM) => Promise<void>) {
    const client = new InstaVM(apiKey);
        await callback(client);

await withInstaVM('your_api_key', async (client) => {
    const result = await client.execute('print("Hello, World!")');

## Version Information ​

- **Current Version**: 0.2.2
- **Repository**:
- **npm Package**:

## Next Steps ​

- Python SDK
- Authentication Guide

- Features
- Installation
- Quick Start
  - Code Execution
  - File Upload
- Client Configuration
  - Basic Configuration
  - Using Environment Variables
- Error Handling
- Async Execution
- Infrastructure managers
  - VM, clone, and snapshots
  - Volumes, files, checkpoints, and VM mounts
  - Shares, computer use, and platform APIs
- Browser Automation
  - Basic Browser Usage
  - Advanced Browser Interactions
  - Browser Session Management
  - Context Manager Pattern
- CommonJS Usage
- API Reference
  - InstaVM Client
  - Configuration Options
  - Error Types
- Requirements
- Best Practices
  - Resource Management
- Version Information
- Next Steps
