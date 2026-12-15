// Node consumer. Parses signed bytes and evaluates rules and evidence locally.
import { createHash, createPublicKey, verify } from 'node:crypto';
import { createInterface } from 'node:readline';

class Block extends Error {}
const assert = (condition, code) => { if (!condition) throw new Block(code); };
const own = (object, key) => Object.hasOwn(object, key);
const record = object => object !== null && typeof object === 'object' && !Array.isArray(object);
const string = value => typeof value === 'string' && value.length > 0;
const list = value => Array.isArray(value) && value.every(string) && new Set(value).size === value.length;
const exact = (object, required, optional = []) => record(object) &&
  required.every(key => own(object, key)) && Object.keys(object).every(key => required.includes(key) || optional.includes(key));
const digest = value => createHash('sha256').update(value).digest('hex');

function rawJson(hex) {
  assert(typeof hex === 'string' && /^(?:[0-9a-f]{2})+$/.test(hex), 'decode');
  let input;
  try { input = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(Buffer.from(hex, 'hex')); }
  catch { throw new Block('decode'); }
  let at = 0;
  const blanks = () => { while (/[\t\r\n ]/.test(input[at] ?? '')) at++; };
  const accept = token => { blanks(); if (input[at] === token) { at++; return true; } return false; };
  const expect = token => assert(accept(token), 'decode');
  function text() {
    blanks();
    const token = /^"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"/u.exec(input.slice(at));
    assert(token, 'decode');
    at += token[0].length;
    const value = JSON.parse(token[0]);
    assert(value.isWellFormed(), 'decode');
    return value;
  }
  function value(depth = 0) {
    assert(depth < 128, 'decode');
    blanks();
    if (input[at] === '"') return text();
    if (accept('{')) {
      const object = Object.create(null);
      if (!accept('}')) {
        do {
          const key = text();
          assert(/^[A-Za-z0-9_-]+$/.test(key) && !own(object, key), 'decode');
          expect(':');
          object[key] = value(depth + 1);
        } while (accept(','));
        expect('}');
      }
      return object;
    }
    if (accept('[')) {
      const array = [];
      if (!accept(']')) {
        do { array.push(value(depth + 1)); } while (accept(','));
        expect(']');
      }
      return array;
    }
    const literal = /^(true|false|null|-?(?:0|[1-9][0-9]*))(?=[\t\r\n ,}\]]|$)/.exec(input.slice(at));
    assert(literal && literal[0] !== '-0', 'decode');
    at += literal[0].length;
    const primitive = JSON.parse(literal[0]);
    assert(typeof primitive !== 'number' || Number.isSafeInteger(primitive), 'decode');
    return primitive;
  }
  const decoded = value();
  blanks();
  assert(at === input.length, 'decode');
  return decoded;
}

function canonical(value) {
  if (record(value)) {
    const members = Object.keys(value).sort().map(key => `${JSON.stringify(key)}:${canonical(value[key])}`);
    return `{${members.join(',')}}`;
  }
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`;
  return JSON.stringify(value);
}

const isSame = (left, right) => canonical(left) === canonical(right);
const commonFields = ['v', 'canon', 'required', 'iat', 'exp'];
const permittedFields = {
  policy: ['arm', 'actor', 'mission', 'epoch', 'nonce', 'rev', 'rules', 'requirements'],
  evidence: ['id', 'test', 'ver', 'actor', 'scopes', 'deps', 'proof', 'proof_id', 'capture'],
  approval: ['approval_id', 'actor', 'mission', 'epoch', 'nonce', 'rev', 'scope', 'action', 'outage'],
};
function openPacket(hex, type, job, receipts, label) {
  const packet = rawJson(hex);
  assert(exact(packet, ['kid', 'kind', 'body', 'sig']) && packet.kind === type && string(packet.kid) &&
         typeof packet.sig === 'string' && /^[a-f0-9]{128}$/.test(packet.sig), 'packet_shape');
  const credential = job.trust[packet.kid];
  assert(credential !== undefined, 'unknown_issuer');
  assert(credential.role === type, 'issuer_role');
  assert(!job.context.disabled_roles.includes(type), 'issuer_disabled');
  const signed = Buffer.from(canonical({ kind: type, body: packet.body, kid: packet.kid }));
  const encodedKey = Buffer.concat([Buffer.from('302a300506032b6570032100', 'hex'), Buffer.from(credential.public_hex, 'hex')]);
  const publicKey = createPublicKey({ key: encodedKey, format: 'der', type: 'spki' });
  assert(verify(null, Buffer.concat([Buffer.from('PA-SDV-EXP-002\0'), signed]), publicKey,
                Buffer.from(packet.sig, 'hex')), 'signature');
  const body = packet.body;
  receipts[label] = { signed_sha256: digest(signed), body_sha256: digest(canonical(body)) };
  assert(exact(body, commonFields.concat(permittedFields[type]), ['extensions']) &&
         [body.iat, body.exp].every(Number.isSafeInteger), 'body_shape');
  assert(body.canon === 'sdv-int/1', 'unsupported_profile');
  assert(body.v === '1.0' || body.v === '1.1', 'unsupported_version');
  assert(Array.isArray(body.required) && body.required.length === 0, 'unsupported_feature');
  if (own(body, 'extensions')) {
    assert(body.v === '1.1' && exact(body.extensions, ['label']) &&
           typeof body.extensions.label === 'string', 'unsupported_extension');
  }
  return body;
}

function sppSelection(policy, context) {
  const data = policy.rules;
  assert(exact(data, ['spp_version', 'policy_id', 'policy_version', 'authority', 'root_space', 'spaces']) &&
         data.spp_version === '0.1' && data.policy_version === policy.rev && Array.isArray(data.spaces), 'rules_shape');
  const scopes = new Map();
  for (const space of data.spaces) {
    assert(exact(space, ['id', 'parent', 'rules']) && string(space.id) &&
           Array.isArray(space.rules) && !scopes.has(space.id), 'rules_shape');
    for (const rule of space.rules) {
      assert(exact(rule, ['action', 'decision', 'actor'], ['requires', 'obligations']) &&
             exact(rule.action, ['family', 'name']) && [rule.action.family, rule.action.name].every(string) &&
             exact(rule.actor, ['ids']) && list(rule.actor.ids) &&
             [ 'permit', 'deny', 'conditional' ].includes(rule.decision) &&
             list(rule.requires ?? []) && (rule.decision !== 'conditional' || rule.requires?.length > 0) &&
             Array.isArray(rule.obligations ?? []) &&
             (rule.obligations ?? []).every(item => exact(item, ['type']) && string(item.type)), 'rules_shape');
    }
    scopes.set(space.id, space);
  }
  assert(scopes.get(data.root_space)?.parent === null, 'rules_shape');
  const ancestry = new Map();
  for (const start of scopes.keys()) {
    const path = [];
    for (let cursor = start; cursor !== null; cursor = scopes.get(cursor).parent) {
      assert(scopes.has(cursor) && !path.includes(cursor), 'rules_shape');
      path.push(cursor);
    }
    assert(path.at(-1) === data.root_space, 'rules_shape');
    ancestry.set(start, path);
  }
  assert(ancestry.has(context.scope), 'unknown_scope');
  const chain = ancestry.get(context.scope).flatMap(id => scopes.get(id).rules);
  const selected = chain.find(rule => rule.actor.ids.includes(context.actor) &&
    `${rule.action.family}/${rule.action.name}` === context.action);
  return selected ? { effect: selected.decision, grants: selected.requires ?? [],
    obligations: (selected.obligations ?? []).map(item => item.type) } : { effect: 'deny', grants: [], obligations: [] };
}

function indexClaims(rows) {
  assert(Array.isArray(rows), 'rules_shape');
  const index = new Map();
  for (const row of rows) {
    assert(exact(row, ['action', 'effect'], ['grant', 'obligation']) && string(row.action) &&
           !index.has(row.action) && ['permit', 'deny', 'conditional'].includes(row.effect) &&
           (row.effect !== 'conditional' || string(row.grant)) &&
           (!own(row, 'obligation') || string(row.obligation)), 'rules_shape');
    index.set(row.action, row);
  }
  return index;
}

function groupedSelection({ rules }, context) {
  assert(exact(rules, ['scopes', 'defaults', 'groups']) && list(rules.scopes) && Array.isArray(rules.groups), 'rules_shape');
  const defaults = indexClaims(rules.defaults);
  const groups = new Map();
  for (const group of rules.groups) {
    assert(exact(group, ['scopes', 'overrides']) && list(group.scopes), 'rules_shape');
    const index = indexClaims(group.overrides);
    for (const scope of group.scopes) {
      assert(rules.scopes.includes(scope) && !groups.has(scope), 'rules_shape');
      groups.set(scope, index);
    }
  }
  assert(rules.scopes.includes(context.scope), 'unknown_scope');
  const selected = groups.get(context.scope)?.get(context.action) ?? defaults.get(context.action);
  return { effect: selected?.effect ?? 'deny', grants: selected?.grant ? [selected.grant] : [],
    obligations: selected?.obligation ? [selected.obligation] : [] };
}

function catalog(rows) {
  assert(Array.isArray(rows) && rows.length > 0, 'body_shape');
  const byId = new Map();
  for (const item of rows) {
    assert(exact(item, ['id', 'test', 'ver', 'min', 'deps']) && string(item.id) &&
           [item.ver, item.min].every(Number.isSafeInteger) && list(item.deps) && !byId.has(item.id), 'body_shape');
    assert(['count', 'image', 'report'].includes(item.id) && item.test === item.id + '-test' &&
           item.ver === 1, 'unsupported_test');
    byId.set(item.id, item);
  }
  return [...byId.keys()].sort().map(id => byId.get(id));
}

const current = (body, tick) => body.iat <= tick && tick < body.exp;

function inspectProof(wire, requirement, job, fresh, receipts) {
  const { context } = job;
  if (wire === undefined || wire === null) return 'missing';
  try {
    const body = openPacket(wire, 'evidence', job, receipts, `${fresh ? 'fresh' : 'old'}:${requirement.id}`);
    assert(body.id === requirement.id && body.test === requirement.test && body.ver === requirement.ver, 'test');
    assert(body.actor === context.actor, 'subject');
    assert(list(body.scopes) && body.scopes.includes(context.scope), 'scope');
    assert(string(body.proof_id) && !context.revoked.includes(body.proof_id), 'revoked');
    assert(current(body, context.now), 'lifetime');
    assert(string(body.capture) && (!fresh || body.capture === context.nonce), 'capture');
    const currentDeps = Object.fromEntries(requirement.deps.map(id => [id, context.deps[id]]));
    assert(isSame(currentDeps, body.deps), 'dependencies');
    assert(Number.isSafeInteger(body.proof) && body.proof >= requirement.min, 'threshold');
    return 'valid';
  } catch (e) { if (e instanceof Block) return e.message; throw e; }
}

function assess(job) {
  const context = job.context;
  const packet = job.packets;
  const output = { stage: 'prerequisite', reason: null, action: null, retained: [], invalidated: [],
    requested: [], checks: {}, receipts: {}, fresh_checks: {}, release: 'blocked', release_reason: null };
  let requirements;
  try {
    assert(context.transport, 'transport');
    assert(context.clock, 'clock');
    output.stage = 'artifact';
    const policy = openPacket(packet.policy, 'policy', job, output.receipts, 'policy');
    assert(policy.arm === job.arm, 'wrong_arm');
    requirements = catalog(policy.requirements);
    output.stage = 'binding';
    for (const [key, diagnosis] of [['actor', 'subject'], ['mission', 'mission'], ['epoch', 'epoch'],
      ['rev', 'policy_revision'], ['nonce', 'challenge']]) {
      assert(isSame(policy[key], context[key]), diagnosis);
    }
    assert(current(policy, context.now), 'policy_lifetime');
    assert(!context.spent.includes(context.nonce), 'replay');
    output.stage = 'authorization';
    output.action = 'rejected';
    const selected = job.arm === 'spp' ? sppSelection(policy, context) : groupedSelection(policy, context);
    output.action = selected.effect === 'conditional' && selected.grants.every(x => context.grants.includes(x))
      ? 'permit' : selected.effect;
    assert(output.action === 'permit', output.action);
    assert(selected.obligations.every(x => x === 'count-only'), 'unsupported_obligation');
    assert(selected.obligations.every(x => context.obligations.includes(x)), 'obligation_ack');
    output.stage = 'mission';
    if (!context.report_link) {
      assert(context.action !== 'data/transmit', 'report_link');
      assert(packet.approval !== null, 'approval_missing');
      const approval = openPacket(packet.approval, 'approval', job, output.receipts, 'approval');
      assert(!context.revoked.includes(approval.approval_id), 'approval_revoked');
      assert(current(approval, context.now), 'approval_lifetime');
      const fields = ['actor', 'mission', 'epoch', 'nonce', 'rev', 'scope', 'action', 'outage'];
      assert(context.action === 'sensing/count' && fields.every(key => isSame(approval[key], context[key])), 'approval_binding');
    }
    output.stage = 'evidence';
    assert(requirements.every(row => row.deps.every(id => own(context.deps, id))), 'dependency_missing');
    for (const row of requirements) {
      const outcome = inspectProof(packet.old[row.id], row, job, false, output.receipts);
      output.checks[row.id] = outcome;
      if (outcome !== 'valid') output.invalidated.push(row.id);
      (outcome === 'valid' && job.mode === 'selective' ? output.retained : output.requested).push(row.id);
    }
    output.stage = 'ready';
  } catch (e) {
    if (!(e instanceof Block)) throw e;
    output.reason = output.release_reason = e.message;
    return output;
  }
  if (job.op === 'finish') {
    if (Object.keys(packet.fresh).some(id => !output.requested.includes(id))) {
      output.release_reason = 'unexpected_fresh';
      return output;
    }
    for (const row of requirements.filter(entry => output.requested.includes(entry.id))) {
      output.fresh_checks[row.id] = inspectProof(packet.fresh[row.id], row, job, true, output.receipts);
    }
    const insufficient = Object.entries(output.fresh_checks).find(([, outcome]) => outcome !== 'valid');
    if (insufficient) output.release_reason = `fresh_${insufficient.join('_')}`;
    else output.release = 'granted';
  }
  return output;
}

for await (const line of createInterface({ input: process.stdin })) {
  process.stdout.write(JSON.stringify(assess(JSON.parse(line))) + '\n');
}
