targetScope = 'resourceGroup'

param region string = resourceGroup().location
param msi_name string
param sreAgentName string
param agentMode string
param agentAccesLevel string
param agentModelProvider string
param agentDefaultModel string
param agentUpgradeChannel string


module uami 'identity/msi.bicep' = {
  params: {
    msiNname: msi_name
    region: region
  }
}

module sreAgent 'agent/agent.bicep' = {
  params: {
    sreAgentName: sreAgentName
    uamiId: uami.outputs.uamiId
    agentMode: agentMode
    agentAccessLevel: agentAccesLevel
    agentModelProvider: agentModelProvider
    agentUpgradeChannel: agentUpgradeChannel
    agentDefaultModel: agentDefaultModel
  }
}
