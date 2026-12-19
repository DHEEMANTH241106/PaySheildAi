import type { NavigatorScreenParams } from '@react-navigation/native';

export type TabParamList = {
  Home: undefined;
  Security: undefined;
  Intelligence: undefined;
  Agent: undefined;
  Settings: undefined;
};

export type RootStackParamList = {
  Welcome: undefined;
  MainTabs: NavigatorScreenParams<TabParamList> | undefined;
  Communication: undefined;
  Transaction: undefined;
  Screenshot: undefined;
  Merchant: undefined;
  History: undefined;
};
