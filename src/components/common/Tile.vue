<template lang="html">
  <v-list-item class="process-tile">
    <template v-slot:prepend>
      <v-checkbox-btn
        hide-details
        v-model="selectedProcesses"
        :value="process.uid"
      ></v-checkbox-btn>
    </template>

    <v-list-item-title class="process-tile-title">
      <CircusTitle :process="process" stacked></CircusTitle>
    </v-list-item-title>

    <template v-slot:append>
      <ProcessState :state="process.statename"></ProcessState>
      <v-btn-group density="compact">
        <v-btn variant="flat" icon @click="restartProcess(process)">
          <v-icon color="green">
            <template v-if="process.running">mdi-autorenew</template>
            <template v-else>mdi-play</template>
          </v-icon>
        </v-btn>
        <v-btn
          variant="flat"
          icon
          @click="stopProcess(process)"
          :disabled="!process.running"
        >
          <v-icon :color="process.running ? 'red' : 'gray'">mdi-stop</v-icon>
        </v-btn>
        <v-menu open-on-click>
          <template v-slot:activator="{ props }">
            <v-btn
              variant="flat"
              icon="mdi-dots-vertical"
              v-bind="props"
            ></v-btn>
          </template>
          <v-list>
            <v-list-item @click="viewDetails(process)">
              <v-list-item-title
                ><v-icon size="small" class="mr-2">mdi-information</v-icon
                >Info</v-list-item-title
              >
            </v-list-item>
            <v-list-item
              @click="viewLog(process, 'out')"
              v-if="process.logfile"
            >
              <v-list-item-title
                ><v-icon size="small" class="mr-2"
                  >mdi-file-document-alert-outline</v-icon
                >Log stdout</v-list-item-title
              >
            </v-list-item>
            <v-list-item
              @click="viewLog(process, 'err')"
              v-if="process.stderr_logfile"
            >
              <v-list-item-title
                ><v-icon size="small" class="mr-2"
                  >mdi-file-document-alert-outline</v-icon
                >Log stderr</v-list-item-title
              >
            </v-list-item>
          </v-list>
        </v-menu>
      </v-btn-group>
    </template>
  </v-list-item>
</template>

<script setup>
import CircusTitle from "@/components/process/CircusTitle.vue";
import ProcessState from "./State";
import { useAppStore } from "@/stores/app";

const store = useAppStore();

const { process } = defineProps(["process"]);

const selectedProcesses = computed({
  get() {
    return store.selectedProcesses;
  },
  set(newValue) {
    store.setSelectedProcesses(newValue);
  },
});

const restartProcess = (process) => {
  store.restartProcesses([process.uid]);
};

const stopProcess = (process) => {
  store.stopProcesses([process.uid]);
};

const viewLog = (process, stream) => {
  store.setLog({
    process,
    stream,
    visible: true,
  });
};

const viewDetails = (process) => {
  store.setProcessDetails({
    process,
    visible: true,
  });
};
</script>

<style scoped>
:deep(.v-btn--disabled.v-btn--variant-elevated .v-btn__overlay),
:deep(.v-btn--disabled.v-btn--variant-flat .v-btn__overlay) {
  opacity: 0;
}

.process-tile {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem 0.5rem;
}

.process-tile :deep(.v-list-item__content) {
  flex: 1 1 11rem;
  min-width: 0;
}

.process-tile-title {
  overflow: visible;
}

.process-tile :deep(.v-list-item__append) {
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 0.25rem 0.5rem;
  margin-inline-start: auto;
  max-width: 100%;
}
</style>
