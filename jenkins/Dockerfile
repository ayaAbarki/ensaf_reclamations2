# Jenkins prêt à l'emploi : plugins installés, admin et job créés automatiquement,
# client Docker inclus pour piloter le Docker de la machine hôte.
FROM jenkins/jenkins:lts-jdk21

USER root
# Client Docker + plugins compose/buildx (binaires statiques copiés depuis l'image officielle)
COPY --from=docker:27-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker:27-cli /usr/local/libexec/docker/cli-plugins/ /usr/local/libexec/docker/cli-plugins/

USER jenkins
COPY plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt

COPY casc.yaml /usr/share/jenkins/casc.yaml
ENV CASC_JENKINS_CONFIG=/usr/share/jenkins/casc.yaml \
    JAVA_OPTS="-Djenkins.install.runSetupWizard=false"
