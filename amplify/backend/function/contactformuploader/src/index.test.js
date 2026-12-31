const { test, after } = require('node:test')
const assert = require('node:assert/strict')
const { SESClient, SendEmailCommand } = require('@aws-sdk/client-ses')
const { handler } = require('./index')
const originalSend = SESClient.prototype.send
const originalEmail = process.env.SES_EMAIL
after(() => {
  SESClient.prototype.send = originalSend
  if (originalEmail === undefined) delete process.env.SES_EMAIL
  else process.env.SES_EMAIL = originalEmail
})
test('sends exactly one SES command for each INSERT, with original payload', async () => {
  process.env.SES_EMAIL = 'unit@example.test'
  const sent = []
  SESClient.prototype.send = async command => { sent.push(command); return {} }
  const record = {eventName: 'INSERT', dynamodb: {NewImage: {name: {S:'Example'}, email: {S:'sender@example.test'}}}}
  assert.deepEqual(await handler({Records:[{eventName:'MODIFY'},record,{eventName:'REMOVE'}]}), {status:'done'})
  assert.equal(sent.length, 1)
  assert.ok(sent[0] instanceof SendEmailCommand)
  assert.deepEqual(sent[0].input, {Destination:{ToAddresses:['unit@example.test']},Source:'unit@example.test',Message:{Subject:{Data:'Requesting Information'},Body:{Text:{Data:'My name is Example. You can reach me at sender@example.test'}}}})
})
test('propagates delivery failure for Lambda retry', async () => {
  SESClient.prototype.send = async () => { throw new Error('test failure') }
  await assert.rejects(handler({Records:[{eventName:'INSERT',dynamodb:{NewImage:{name:{S:'Example'},email:{S:'sender@example.test'}}}}]}), /test failure/)
})
