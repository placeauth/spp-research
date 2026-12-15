// Node fixture issuer. Uses Node's Ed25519 and its own packet construction.
import { createHash, createPrivateKey, sign as edSign } from 'node:crypto';
import { createInterface } from 'node:readline';

const profile = () => ({ v: '1.0', canon: 'sdv-int/1', required: [] });
const hash = input => createHash('sha256').update(input).digest('hex');
const serialize = value => {
  if (Array.isArray(value)) return '[' + value.map(serialize).join(',') + ']';
  if (value !== null && typeof value === 'object') {
    return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + serialize(value[key])).join(',') + '}';
  }
  return JSON.stringify(value);
};
const put = (object, names) => Object.fromEntries(names.map(name => [name, object[name]]));
const digestBody = body => hash(serialize(body));

function publish(kind, body, role = kind, distortion) {
  const kid = 'js-' + role;
  const claim = { body, kid, kind };
  const encoded = Buffer.from(serialize(claim));
  const seed = createHash('sha256').update('EXP002 TEST ONLY ' + kid).digest();
  const der = Buffer.concat([Buffer.from('302e020100300506032b657004220420', 'hex'), seed]);
  const key = createPrivateKey({ key: der, format: 'der', type: 'pkcs8' });
  let sig = edSign(null, Buffer.concat([Buffer.from('PA-SDV-EXP-002\0'), encoded]), key).toString('hex');
  if (distortion === 'tamper') sig = (sig[0] === '0' ? '1' : '0') + sig.slice(1);
  // Reversed envelope insertion order, literal Unicode and pretty white space.
  let raw = Buffer.from(JSON.stringify({ sig, body, kid, kind }, null, 1));
  const inject = new Map([
    ['duplicate', Buffer.from('{"kind":"policy",')],
    ['negative_zero', Buffer.from('{"probe":-0,')],
    ['unsafe_integer', Buffer.from('{"probe":9007199254740992,')],
    ['utf8', Buffer.from([123, 34, 255, 34, 58, 49, 44])],
  ]);
  if (inject.has(distortion)) raw = Buffer.concat([inject.get(distortion), raw.subarray(1)]);
  return { wire: raw.toString('hex'), signed_sha256: hash(encoded), body_sha256: digestBody(body) };
}

function policyRules({ arm, context, facts, rules }) {
  const inherited = rules.defaults.map(rule => rule.action === 'data/transmit' && facts.rule_obligation
    ? { ...rule, obligation: facts.rule_obligation } : rule);
  if (arm === 'manifest') {
    return { scopes: Object.keys(rules.scopes), defaults: inherited, groups: rules.groups };
  }
  const convert = ({ action, effect, grant, obligation }) => {
    const [family, name] = action.split('/');
    return { action: { family, name }, decision: effect, actor: { ids: [context.actor] },
      ...(grant === undefined ? {} : { requires: [grant] }),
      ...(obligation === undefined ? {} : { obligations: [{ type: obligation }] }) };
  };
  const spaces = Object.entries(rules.scopes).map(([id, parent]) => {
    const selected = parent === null ? inherited :
      (rules.groups.find(group => group.scopes.includes(id))?.overrides ?? []);
    return { parent, id, rules: selected.map(convert) };
  });
  return { policy_id: 'warehouse', spp_version: '0.1', policy_version: context.rev,
    authority: { id: 'warehouse' }, root_space: rules.root, spaces };
}

const currentRequirements = job => job.requirements.map(row => ({ ...row, ...job.facts.requirements?.[row.id] }));

function proof(row, context, claim) {
  return { ...profile(), id: row.id, test: row.test, ver: row.ver, actor: context.actor,
    deps: put(context.deps, row.deps), ...claim };
}

function issue(job) {
  const { facts, context, arm } = job;
  const policy = publish('policy', {
    ...profile(), ...put(context, ['actor', 'mission', 'epoch', 'nonce', 'rev']),
    rules: policyRules(job), requirements: currentRequirements(job), arm, iat: 4, exp: 30, ...facts.policy,
  }, facts.policy_signer, facts.wire);
  const old = Object.fromEntries(job.requirements.filter(r => !facts.omit?.includes(r.id)).map(r => [
    r.id, publish('evidence', proof(r, job.base, {
      scopes: job.old_qualified_scopes[r.id], proof: 8, proof_id: 'old:' + r.id,
      capture: 'prior-capture', iat: 2, exp: 20, ...facts.old?.[r.id],
    }), undefined, facts.old_wire?.[r.id]),
  ]));
  const approval = facts.approval === undefined ? null : publish('approval', {
    ...profile(), ...put(context, ['actor', 'mission', 'epoch', 'nonce', 'rev', 'scope', 'action', 'outage']),
    approval_id: 'approval:count', iat: 4, exp: 20, ...facts.approval,
  });
  return { policy, old, approval };
}

function requalify(job) {
  const { context, facts } = job;
  const catalog = new Map(currentRequirements(job).map(row => [row.id, row]));
  const executed = job.requested.map(id => {
    const measured = facts.measurements?.[id] ?? 9;
    const packet = publish('evidence', proof(catalog.get(id), context, {
      scopes: [context.scope], proof: measured, proof_id: 'fresh:' + id, iat: context.now,
      exp: context.now + 5, capture: context.nonce, ...facts.fresh?.[id],
    }));
    return { id, measured, packet };
  });
  return {
    fresh: Object.fromEntries(executed.map(({ id, packet }) => [id, packet])),
    tests: executed.map(({ id, measured }) => ({ id, observed_value: measured, tick: context.now })),
  };
}

const stdin = createInterface({ input: process.stdin });
for await (const line of stdin) {
  const job = JSON.parse(line);
  const output = job.op === 'issue' ? issue(job) : requalify(job);
  process.stdout.write(JSON.stringify(output) + '\n');
}
