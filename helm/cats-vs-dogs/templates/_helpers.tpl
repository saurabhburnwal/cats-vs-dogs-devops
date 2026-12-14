{{- define "cats.labels" -}}
app: cats-vs-dogs
app.kubernetes.io/instance: {{ .Release.Name | quote }}
{{- end }}

{{- define "cats.webLabels" -}}
{{ include "cats.labels" . }}
component: web
{{- end }}

{{- define "cats.redisLabels" -}}
{{ include "cats.labels" . }}
component: redis
{{- end }}
