// Pipeline CI/CD: cfn-lint -> pruebas -> build de imagen Docker -> deploy con CloudFormation.
// Requisitos en el agente: python3, docker, aws cli. Credenciales de AWS por el entorno del agente/credencial de Jenkins
// (nunca en este archivo). Parámetros EQUIPO y LAB_ROLE_ARN del job.
pipeline {
  agent any

  parameters {
    string(name: 'EQUIPO', defaultValue: '', description: 'Nombre del equipo en minúsculas')
    string(name: 'LAB_ROLE_ARN', defaultValue: '', description: 'ARN de LabRole (AWS Academy)')
    booleanParam(name: 'DESPLEGAR', defaultValue: false, description: 'Desplegar en AWS (solo desde main)')
  }

  environment {
    AWS_REGION = 'us-east-1'
    IMAGEN = 'gtn-grafana-indicadores'
  }

  stages {
    stage('Preparar entorno') {
      steps {
        sh '''
          python3 -m venv .venv
          . .venv/bin/activate
          pip install -q -r requirements.txt
        '''
      }
    }

    stage('cfn-lint') {
      steps {
        sh '. .venv/bin/activate && cfn-lint iac/main.yaml -i W3002'
      }
    }

    stage('Pruebas') {
      steps {
        sh '. .venv/bin/activate && pytest tests -q'
      }
    }

    stage('Build imagen Docker') {
      steps {
        // La imagen empaqueta Grafana + plugin Athena + provisioning/dashboards.
        sh 'docker build -t ${IMAGEN}:${BUILD_NUMBER} .'
      }
    }

    stage('Deploy') {
      when {
        allOf {
          branch 'main'
          expression { return params.DESPLEGAR && params.EQUIPO?.trim() }
        }
      }
      steps {
        sh '''
          . .venv/bin/activate
          EQUIPO="${EQUIPO}" LAB_ROLE_ARN="${LAB_ROLE_ARN}" ./scripts/deploy.sh
        '''
      }
    }
  }

  post {
    always { cleanWs() }
  }
}
