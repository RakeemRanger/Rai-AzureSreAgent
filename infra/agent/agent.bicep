targetScope = 'resourceGroup'

param sreAgentName string
param region string = resourceGroup().location
param uamiId string
param agentAccessLevel string
param agentMode string
param agentModelProvider string
param agentDefaultModel string =  'Automatic'
param agentUpgradeChannel string

resource sreAgentAccount 'Microsoft.App/agents@2026-07-01' = {
  name: sreAgentName
  location: region
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${uamiId}': {}
    }
  }
  properties: {
    actionConfiguration: {
      identity: uamiId
      accessLevel: agentAccessLevel
      mode: agentMode
    }
    upgradeChannel: agentUpgradeChannel
    defaultModel: {
      provider: agentModelProvider
      name: agentDefaultModel
    }
  }
}

output agentEndpoint string = sreAgentAccount.properties.agentEndpoint
output agentId string = sreAgentAccount.id
output agentClientId string = sreAgentAccount.properties.agentIdentity.clientId

