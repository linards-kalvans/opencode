const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = process.argv[2];
const source = file => fs.readFileSync(path.join(root, file), 'utf8')
  .replace(/^import[\s\S]*?from ['"][^'"]+['"];\n/gm, '')
  .replace(/export /g, '');
const replies = [];
const logger = { log() {}, error() {}, warn() {} };
const permissions = vm.createContext({
  console, setTimeout, clearTimeout, createLogger: () => logger, LogPrefix: {},
  getOpencodeClient: () => ({
    permission: { reply: async value => { replies.push(value); return {}; } },
    session: { status: async () => ({ data: {} }) },
  }),
});
vm.runInContext(source('dist/commands/permissions.js'), permissions);
const pending = vm.runInContext('pendingPermissionContexts', permissions);
const context = () => ({
  permission: { id: 'request', sessionID: 'session' }, requestIds: ['request'],
  directory: '/tmp/project', thread: { id: 'thread', messages: { fetch: async () => ({ edit: async () => {} }) } },
});
const interaction = () => ({
  customId: 'permission_once:hash', channelId: 'thread', member: {}, guild: {},
  isButton: () => true, isChatInputCommand: () => false, isAutocomplete: () => false,
  deferUpdate: async function () { this.deferred = true; }, editReply: async () => {},
});

(async () => {
  pending.set('hash', context());
  const failed = interaction();
  failed.deferUpdate = async () => { throw new Error('Discord timeout'); };
  await assert.rejects(permissions.handlePermissionButton(failed), /Discord timeout/);
  assert.equal(pending.has('hash'), true);
  assert.equal(replies.length, 0);
  console.log('PASS failed acknowledgement preserves pending request');

  await permissions.handlePermissionButton(interaction());
  assert.equal(pending.has('hash'), false);
  assert.equal(replies.length, 1);
  console.log('PASS retry after acknowledgement failure replies once');

  pending.set('hash', context());
  assert.equal(permissions.hasLocalPendingPermission(interaction()), true);
  assert.equal(permissions.hasLocalPendingPermission({ ...interaction(), channelId: 'wrong-thread' }), false);
  assert.equal(permissions.hasLocalPendingPermission({ ...interaction(), customId: 'other:hash' }), false);
  console.log('PASS ownership requires local pending request and matching thread');

  let callback;
  let routingCalls = 0;
  let authorized = true;
  let permissionCalls = 0;
  const handler = vm.createContext({
    Events: { InteractionCreate: 'interaction' }, MessageFlags: { Ephemeral: 64 },
    createLogger: () => logger, LogPrefix: {},
    hasLocalPendingPermission: permissions.hasLocalPendingPermission,
    hasKimakiBotPermission: () => authorized,
    handlePermissionButton: async value => { permissionCalls++; await permissions.handlePermissionButton(value); },
    reserveThreadIngress: () => { routingCalls++; throw new Error('Must bypass ingress'); },
    getChannelDirectory: () => { routingCalls++; throw new Error('Must bypass slow lookup'); },
  });
  vm.runInContext(source('dist/interaction-handler.js'), handler);
  handler.registerInteractionHandler({ discordClient: { on: (name, fn) => { callback = fn; } }, appId: 'app' });
  await callback(interaction());
  assert.equal(routingCalls, 0);
  assert.equal(permissionCalls, 1);
  console.log('PASS owned permission acknowledges without ingress or ownership I/O');

  pending.set('hash', context());
  authorized = false;
  let denied = false;
  await callback({ ...interaction(), reply: async () => { denied = true; } });
  assert.equal(denied, true);
  assert.equal(permissionCalls, 1);
  assert.equal(pending.has('hash'), true);
  console.log('PASS unauthorized click cannot consume or grant permission');
})().catch(error => { console.error(error); process.exitCode = 1; });
