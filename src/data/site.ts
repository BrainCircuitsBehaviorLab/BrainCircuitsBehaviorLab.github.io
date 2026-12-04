// Small shared facts used across pages. Edit here, not in the pages.
export const site = {
  name: 'Brain Circuits and Behavior Lab',
  short: 'BCB Lab',
  email: 'braincircuitsbehavior@gmail.com',
  address: {
    org: 'Fundació de Recerca Clínic Barcelona – Institut d’Investigacions Biomèdiques August Pi i Sunyer (IDIBAPS)',
    main: ['Centre Esther Koplowitz', 'Carrer del Rosselló 149-153', '08036 Barcelona, Spain'],
    rostower: ['Rostower Building', 'c. Comte d’Urgell 204-208', '08036 Barcelona, Spain'],
  },
  map: { lat: 41.3885899, lng: 2.1508862 },
  links: {
    idibaps: 'http://www.clinicbarcelona.org/en/idibaps',
    area: 'http://www.clinicbarcelona.org/en/idibaps/research-areas/clinical-and-experimental-neuroscience',
    barccsyn: 'https://barccsyn.org/',
    github: 'https://github.com/BrainCircuitsBehaviorLab',
  },
};

export const groups = [
  {
    name: 'Theoretical Neurobiology',
    pi: 'Albert Compte',
    piSlug: 'albert-compte',
    url: 'https://www.clinicbarcelona.org/en/idibaps/areas-and-programs/clinical-and-experimental-neuroscience/theoretical-neurobiology-of-cortical-circuits',
    blurb: 'Working memory and its interference, in healthy participants, monkeys, mice, models and patients.',
  },
  {
    name: 'Cortical Circuit Dynamics',
    pi: 'Jaime de la Rocha',
    piSlug: 'jaime-de-la-rocha',
    url: 'https://www.clinicbarcelona.org/en/idibaps/areas-and-programs/clinical-and-experimental-neuroscience/cortical-circuit-dynamics',
    blurb: 'Perceptual decisions, expectations and evidence integration in rodents and humans.',
  },
  {
    name: 'Molecular Circuits of Memory',
    pi: 'Carles Sindreu',
    piSlug: 'carles-sindreu',
    url: '',
    blurb: 'Molecular approaches to map the functional circuits behind decision making and working memory.',
  },
  {
    name: 'Learning Circuits',
    pi: 'Hernando M. Vergara',
    piSlug: 'hernando-martinez-vergara',
    url: 'https://learningcircuitslab.github.io/',
    blurb: 'How the basal ganglia turn experience into learned behaviour.',
  },
];
