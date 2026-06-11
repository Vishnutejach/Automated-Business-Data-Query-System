@description('Azure region for the SQL resources.')
param location string = resourceGroup().location

@description('Azure SQL logical server name. Must be globally unique.')
param sqlServerName string

@description('Database name for the business query app.')
param databaseName string = 'businessquery'

@description('SQL admin username.')
param administratorLogin string

@secure()
@description('SQL admin password.')
param administratorLoginPassword string

@description('Client IP allowed to connect during setup. Restrict this in production.')
param allowedClientIp string

resource sqlServer 'Microsoft.Sql/servers@2023-08-01-preview' = {
  name: sqlServerName
  location: location
  properties: {
    administratorLogin: administratorLogin
    administratorLoginPassword: administratorLoginPassword
    minimalTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
  }
}

resource database 'Microsoft.Sql/servers/databases@2023-08-01-preview' = {
  parent: sqlServer
  name: databaseName
  location: location
  sku: {
    name: 'Basic'
    tier: 'Basic'
  }
}

resource firewallRule 'Microsoft.Sql/servers/firewallRules@2023-08-01-preview' = {
  parent: sqlServer
  name: 'client-setup-ip'
  properties: {
    startIpAddress: allowedClientIp
    endIpAddress: allowedClientIp
  }
}

output sqlServerFqdn string = sqlServer.properties.fullyQualifiedDomainName
output sqlAlchemyUrlPattern string = 'mssql+pyodbc://${administratorLogin}:<password>@${sqlServer.properties.fullyQualifiedDomainName}:1433/${databaseName}?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no'
