// Pipeline CI/CD: cfn-lint -> pruebas -> build de imagen Docker -> deploy.
// Dos modos de despliegue (parámetros del job):
//   DESPLIEGUE_LOCAL: Jenkins corre EN la EC2 del proyecto (Lab 04, InstalarJenkins=true) y actualiza el contenedor
//                     con docker compose en /opt/grafana -> verificación por el puerto 80.
//   DESPLEGAR:        despliega/actualiza toda la infraestructura con CloudFormation (scripts/deploy.sh).
// Requisitos en el agente: python3, docker, aws cli. Credenciales de AWS por el entorno del agente/credencial de Jenkins
// (nunca en este archivo). Parámetros EQUIPO y LAB_ROLE_ARN del job.
pipeline {
  agent any

  parameters {
    string(name: 'EQUIPO', defaultValue: '', description: 'Nombre del equipo en minúsculas')
    string(name: 'LAB_ROLE_ARN', defaultValue: '', description: 'ARN de LabRole (AWS Academy)')
    booleanParam(name: 'DESPLEGAR', defaultValue: false, description: 'Desplegar el stack de CloudFormation (solo desde main)')
    booleanParam(name: 'DESPLIEGUE_LOCAL', defaultValue: true, description: 'Lab 04: actualizar el contenedor de Grafana en esta EC2 con docker compose')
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

    stage('Deploy local en EC2 (docker compose)') {
      when {
        allOf {
          branch 'main'
          expression { return params.DESPLIEGUE_LOCAL }
        }
      }
      steps {
        // /opt/grafana tiene el .env que generó el UserData (credenciales por rol de instancia, nada en el repo).
        sh '''
          for i in $(seq 1 65); do
            [ -f /opt/grafana/.bootstrap-complete ] && break
            sleep 5
          done
          test -f /opt/grafana/.bootstrap-complete
          cp docker-compose.yml /opt/grafana/docker-compose.yml
          rm -rf /opt/grafana/grafana && cp -r grafana /opt/grafana/grafana
          cd /opt/grafana && docker compose --env-file .env up -d --force-recreate
        '''
        // Verificación automática del puerto 80 (HU-04 / Lab 04).
        sh 'for i in $(seq 1 30); do curl -fsS http://localhost/api/health && exit 0; sleep 5; done; exit 1'
      }
    }

    stage('Deploy CloudFormation') {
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
    success { echo 'Las etapas habilitadas finalizaron correctamente' }
    failure { echo 'Pipeline falló: revisar la etapa en rojo y los logs' }
    always { cleanWs() }
  }
}
